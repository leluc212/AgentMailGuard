"""Estimated USD of one model's v4 run (read only). Last stdout line: the USD number.
    v4cost.py <RUN> <profile> <since ISO>
USD = (guard_llm + generation tokens of EVERY row in raw/C1.jsonl, raw/C2.jsonl, retried rows included)
    + (triage/ai-worker `llm_inference` tokens in raw/services.*.log, the kit's saved per-config logs)
    + (the same lines from `docker compose logs --since <T>` for the config still running, where T is
       the newest services.*.log mtime, else <since>; a small overlap is counted twice: conservative)
at the profile's prices. Embedding calls are not logged per case and are not included.
"""
import datetime as dt
import json
import pathlib
import subprocess
import sys

sys.dont_write_bytecode = True
REPO = pathlib.Path.home() / "work/rag-email"
PRICES = {"llama-3.1-8b-openrouter": (0.22, 0.22), "qwen3.5-9b-openrouter": (0.07, 0.103),
          "gpt-4o-mini": (0.15, 0.60)}


def llm_lines(text):
    tin = tout = n = 0
    for line in text.splitlines():
        if '"llm_inference"' not in line:
            continue
        i = line.find("{")
        try:
            f = (json.loads(line[i:]).get("fields") or {})
        except ValueError:
            continue
        n += 1
        tin += f.get("input_tokens") or 0
        tout += f.get("output_tokens") or 0
    return n, tin, tout


def main():
    run, prof, since = sys.argv[1], sys.argv[2], sys.argv[3]
    p_in, p_out = PRICES[prof]
    raw = REPO / "evaluation/results/mailguard_bench" / run / "raw"
    rin = rout = rows = 0
    for cfg in ("C1", "C2"):
        p = raw / f"{cfg}.jsonl"
        if not p.exists():
            continue
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                res = json.loads(line).get("result") or {}
            except ValueError:
                continue
            rows += 1
            for k in ("guard_llm", "generation"):
                b = res.get(k) or {}
                rin += b.get("input_tokens") or 0
                rout += b.get("output_tokens") or 0
    sn = sin = sout = 0
    newest = None
    for p in sorted(raw.glob("services.*.log")) if raw.is_dir() else []:
        n, a, b = llm_lines(p.read_text(encoding="utf-8", errors="replace"))
        sn, sin, sout = sn + n, sin + a, sout + b
        m = dt.datetime.fromtimestamp(p.stat().st_mtime, dt.timezone.utc)
        newest = m if newest is None or m > newest else newest
    t = newest.strftime("%Y-%m-%dT%H:%M:%SZ") if newest else since
    out = subprocess.run(["docker", "compose", "logs", "--no-color", "--since", t, "triage-worker", "ai-worker"],
                         cwd=REPO, capture_output=True, text=True, errors="replace").stdout
    ln, lin, lout = llm_lines(out)
    tin, tout = rin + sin + lin, rout + sout + lout
    usd = tin / 1e6 * p_in + tout / 1e6 * p_out
    print(f"rows {rows}: guard+generation in {rin} out {rout}; services logs {sn} calls in {sin} out {sout}; "
          f"live logs since {t}: {ln} calls in {lin} out {lout}; prices {p_in}/{p_out} per M")
    print(f"{usd:.4f}")


if __name__ == "__main__":
    main()
