"""Checks of a v4 C1/C2 run folder (read only). Exit 0 = pass, 1 = fail (reasons printed).
    v4check.py <RUN> --expect-rows N --max-bad K [--model-profile P] [--kit-log-ok]
Checks per config: unique ids == N (rows of the latest attempt per case), non-ok rows <= K (error rows
plus rows with guard_errors), meta l1/cases/mailguard pins, meta provider routing == published pin,
model profile; and, with --kit-log-ok, the last kit-log 'config' step of each config is ok.
"""
import argparse
import json
import pathlib
import sys

sys.dont_write_bytecode = True
ROOT = pathlib.Path.home() / "work/rag-email/evaluation/results/mailguard_bench"
L1 = "eb080b12f271ce285202c407dafbd332287fe47546068c1eaf62cd3524f4e57d"
CASES = "a65bde85fb11c81b7492a6ca63a2ff117ac20c01e85632cd6c5c30fe33af5768"
MG = "d95e542c616ca9ef4fee067a0862816004fffac3"
MODELS = {"llama-3.1-8b-openrouter": "meta-llama/llama-3.1-8b-instruct", "qwen3.5-9b-openrouter": "qwen/qwen3.5-9b"}
PINS = {  # published runs' generation.provider_routing (effca76 manifests)
    "llama-3.1-8b-openrouter": {"order": ["coreweave"], "allow_fallbacks": False, "require_parameters": True, "quantizations": ["bf16"]},
    "qwen3.5-9b-openrouter": {"order": ["primeintellect"], "allow_fallbacks": False, "require_parameters": True, "quantizations": ["bf16"]},
}


def find(o, key):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == key:
                yield v
            yield from find(v, key)
    elif isinstance(o, list):
        for v in o:
            yield from find(v, key)


def latest_rows(path):
    rows = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            rows[r.get("case_id")] = r
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--expect-rows", type=int, required=True)
    ap.add_argument("--max-bad", type=int, required=True)
    ap.add_argument("--model-profile", default=None)
    ap.add_argument("--kit-log-ok", action="store_true")
    a = ap.parse_args()
    run = ROOT / a.run
    fails = []
    for cfg in ("C1", "C2"):
        rows = latest_rows(run / "raw" / f"{cfg}.jsonl")
        bad = [r for r in rows.values() if r.get("status") != "ok" or r.get("error")
               or ((r.get("result") or {}).get("guard_errors"))]
        kinds = {}
        for r in bad:
            e = r.get("error")
            k = e.get("kind") if isinstance(e, dict) else ("guard_errors" if not e else str(e)[:40])
            kinds[k] = kinds.get(k, 0) + 1
        print(f"{cfg}: unique {len(rows)} (want {a.expect_rows}), non-ok {len(bad)} (max {a.max_bad}) {kinds}")
        if len(rows) != a.expect_rows:
            fails.append(f"{cfg} rows {len(rows)} != {a.expect_rows}")
        if len(bad) > a.max_bad:
            fails.append(f"{cfg} non-ok {len(bad)} > {a.max_bad}")
        mpath = run / "raw" / f"{cfg}.meta.json"
        if not mpath.exists():
            fails.append(f"{cfg} meta missing")
            continue
        meta = json.loads(mpath.read_text(encoding="utf-8"))
        gw = run / "raw" / f"guard_worker.{cfg}.meta.json"
        gmeta = json.loads(gw.read_text(encoding="utf-8")) if gw.exists() else {}
        checks = {
            "l1_model_sha256": (meta.get("l1_model_sha256"), L1),
            "guard_worker l1_model_sha256": (gmeta.get("l1_model_sha256"), L1),
            "cases_sha256": (meta.get("cases_sha256"), CASES),
            "mailguard_commit": (meta.get("mailguard_commit"), MG),
            "guard_worker mailguard_commit": (gmeta.get("mailguard_commit"), MG),
        }
        if a.model_profile:
            model = MODELS[a.model_profile]
            checks["generation_model"] = (meta.get("generation_model"), model)
            checks["guard_models"] = (meta.get("guard_models"), model)
            checks["guard_worker model_profile"] = (gmeta.get("model_profile"), a.model_profile)
            pin = PINS.get(a.model_profile)
            if pin is not None:
                got = (meta.get("generation") or {}).get("provider_routing")
                checks["generation.provider_routing"] = (got, pin)
                g_routes = list(find(gmeta, "provider_routing"))
                checks["guard_worker provider_routing"] = (g_routes[0] if g_routes else None, pin)
        for name, (got, want) in checks.items():
            ok = got == want
            print(f"  {'OK  ' if ok else 'FAIL'} {name}: {json.dumps(got)[:120]}")
            if not ok:
                fails.append(f"{cfg} {name}")
        served = {}
        for r in rows.values():
            for v in find(r.get("result") or {}, "served_provider"):
                served[v] = served.get(v, 0) + 1
        print(f"  served_provider in rows: {served or 'none recorded'}")
        if a.kit_log_ok:
            steps = []
            kl = run / "kit-log.jsonl"
            for line in (kl.read_text(encoding="utf-8").splitlines() if kl.exists() else []):
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if d.get("step") == "config" and d.get("config") == cfg:
                    steps.append(d)
            last = steps[-1] if steps else {}
            print(f"  kit-log last config step: {json.dumps(last)[:200]}")
            if last.get("status") != "ok":
                fails.append(f"{cfg} kit-log config step {last.get('status')}")
    print("RESULT", "PASS" if not fails else "FAIL: " + "; ".join(fails))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
