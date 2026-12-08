#!/usr/bin/env bash
# Read-only progress of the full v4 C1,C2 run (step 7b). Run inside WSL:
#   tr -d '\r' < /mnt/c/AgentMailGuard/.agents/bench/v4run/progress.sh | bash
set -u
H=/mnt/c/AgentMailGuard/.agents/bench/v4run
R=$HOME/work/rag-email/evaluation/results/mailguard_bench/2026-12-08-gpt4omini-v4-c1c2-eb080b12
TOTAL=2143
PID=$(cat $H/s7_full.pid 2>/dev/null || echo "")
START=$(cat $H/s7_full.start 2>/dev/null || echo "")
NOW=$(date -u +%FT%TZ)
if [ -n "$PID" ] && kill -0 "$PID" 2>/dev/null; then ALIVE="alive"; else ALIVE="NOT running"; fi
echo "now $NOW  launcher pid ${PID:-?} $ALIVE  started ${START:-?}"
pgrep -af 'live_v4.py|guard_worker' | sed 's/--case-ids [^ ]*/--case-ids …/' | cut -c1-160
python3 - "$R" "$TOTAL" "$START" "$H/s7_full.rows0" <<'PY'
import collections, datetime as dt, json, pathlib, sys
R, total, start, rows0f = pathlib.Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3], pathlib.Path(sys.argv[4])
now = dt.datetime.now(dt.timezone.utc)
base = {"C1": 50, "C2": 50}
if rows0f.exists():
    base.update(json.loads(rows0f.read_text()))
done_new = 0
for cfg in ("C1", "C2"):
    p = R / "raw" / f"{cfg}.jsonl"
    rows = []
    if p.exists():
        for l in p.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                rows.append(json.loads(l))
            except Exception:
                pass
    st = collections.Counter(r.get("status") for r in rows)
    uniq = len({r.get("case_id") for r in rows})
    errs = sum(1 for r in rows if r.get("error")) + sum(len((r.get("result") or {}).get("guard_errors") or []) for r in rows)
    ek = collections.Counter((r["error"].get("kind") if isinstance(r.get("error"), dict) else str(r.get("error"))[:40]) for r in rows if r.get("error"))
    print(f"{cfg}: rows {len(rows)} (unique {uniq}) of {total}  status {dict(st)}  errors {errs} {dict(ek) if ek else ''}")
    done_new += max(0, uniq - base[cfg])
if start:
    t0 = dt.datetime.fromisoformat(start.replace("Z", "+00:00"))
    el = (now - t0).total_seconds()
    left = 2 * total - sum(base.values()) - done_new
    if done_new > 0:
        rate = el / done_new
        eta = now + dt.timedelta(seconds=rate * left)
        print(f"elapsed {el/60:.1f} min, {done_new} new rows, {rate:.2f} s/row, {left} rows left, ETA ~{eta:%Y-%m-%dT%H:%MZ} ({rate*left/3600:.1f} h; rough, includes setup, C2 pace may differ)")
    else:
        print(f"elapsed {el/60:.1f} min, no new rows yet")
PY
echo "--- last 5 lines of s7_full.out"
tail -n 5 $H/s7_full.out | cut -c1-300
