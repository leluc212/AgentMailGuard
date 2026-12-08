#!/usr/bin/env bash
# Read-only progress of chain_llama_qwen.sh. From PowerShell:
#   wsl bash -lc "tr -d '\r' < /mnt/c/AgentMailGuard/.agents/bench/v4run/chain_progress.sh | bash"
set -u
H=/mnt/c/AgentMailGuard/.agents/bench/v4run
ROOT=$HOME/work/rag-email/evaluation/results/mailguard_bench
PID=$(cat $H/chain.pid 2>/dev/null || echo "")
if [ -n "$PID" ] && kill -0 "$PID" 2>/dev/null; then A="alive"; else A="NOT running"; fi
echo "now $(date -u +%FT%TZ)  chain pid ${PID:-?} $A"
echo "--- chain.status"; cat $H/chain.status 2>/dev/null
echo "--- running"
STATE=$(cat $H/chain.state 2>/dev/null || echo "")
echo "state: ${STATE:-none}"
pgrep -af 'live_v4[a-z0-9_]*\.py --config|guard_worker_v4\.py --config|live\.guard_worker --config|kit_v4[a-z0-9_]*\.py' | cut -c1-170
for run in 2026-12-08-llama31-v4-c1c2-eb080b12 2026-12-08-qwen35-9b-v4-c1c2-eb080b12; do
python3 - "$ROOT/$run" "$STATE" <<'PY'
import collections, datetime as dt, json, pathlib, sys
R, state = pathlib.Path(sys.argv[1]), sys.argv[2].split()
if not (R / "raw").is_dir():
    print(f"{R.name}: not started"); sys.exit()
now = dt.datetime.now(dt.timezone.utc)
cur = None
for cfg in ("C1", "C2"):
    p = R / "raw" / f"{cfg}.jsonl"
    rows = {}
    times = []
    if p.exists():
        for l in p.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                r = json.loads(l)
            except ValueError:
                continue
            rows[r.get("case_id")] = r
            try:
                times.append(dt.datetime.fromisoformat(r["finished_at"].replace("Z", "+00:00")))
            except Exception:
                pass
    st = collections.Counter(r.get("status") for r in rows.values())
    bad = sum(1 for r in rows.values() if r.get("status") != "ok" or r.get("error") or (r.get("result") or {}).get("guard_errors"))
    recent = [t for t in times if (now - t).total_seconds() < 1800]
    rate = None
    if len(recent) >= 5:
        span = (max(recent) - min(recent)).total_seconds()
        rate = span / (len(recent) - 1) if span > 0 else None
    tag = ""
    if times and (now - max(times)).total_seconds() < 300:
        cur = (cfg, len(rows), rate); tag = "  <- running"
    print(f"{R.name} {cfg}: {len(rows)} of 2143 unique, status {dict(st)}, non-ok {bad}" + (f", {rate:.2f} s/row (last 30 min)" if rate else "") + tag)
if cur and cur[2]:
    cfg, n, rate = cur
    left = (2143 - n) + (2143 if cfg == "C1" else 0)
    print(f"  ETA this model ~{(now + dt.timedelta(seconds=rate * left)):%Y-%m-%dT%H:%MZ} ({rate*left/3600:.1f} h at the current pace; excludes reports/retry pass and the next model)")
PY
done
if [ -n "$STATE" ] && [ "$(echo $STATE | wc -w)" -ge 4 ]; then
  set -- $STATE
  echo "USD estimate ($3, $2): $(python3 $H/v4cost.py "$2" "$1" "$4" 2>/dev/null | tail -n 1) (cap 12)"
fi
echo "--- last 8 lines of chain.out"
tail -n 8 $H/chain.out 2>/dev/null | cut -c1-250
