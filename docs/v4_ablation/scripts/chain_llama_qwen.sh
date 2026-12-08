#!/usr/bin/env bash
# Step 8 C: Llama-3.1-8B full run, then Qwen3.5-9B (canary, doctor, smoke, full), C1,C2 on v4. Detached:
#   cd /mnt/c/AgentMailGuard/.agents/bench/v4run && setsid nohup bash x.sh chain_llama_qwen.sh > chain.out 2>&1 < /dev/null &
# One line per step in chain.status: <UTC time> <step> <result>. Any failed check: "STOP <reason>", exit.
# The run in progress is in chain.state: <model> <RUN> <step> <start UTC> <run pid>.
set -u
H=/mnt/c/AgentMailGuard/.agents/bench/v4run
REPO=$HOME/work/rag-email
export PATH="$HOME/.local/bin:$PATH"
LLAMA_RUN=2026-12-08-llama31-v4-c1c2-eb080b12
QWEN_RUN=2026-12-08-qwen35-9b-v4-c1c2-eb080b12
QWEN=qwen3.5-9b-openrouter
LLAMA=llama-3.1-8b-openrouter
USD_CAP=12
COST_EVERY_S=600
STATUS=$H/chain.status
STATE=$H/chain.state
CHAIN_START=$(date -u +%FT%TZ)

now() { date -u +%FT%TZ; }
log() { echo "$(now) $1 $2" | tee -a "$STATUS"; }
stop() { log "$1" "STOP $2"; echo "STOPPED" > "$STATE"; echo "CHAIN_STOPPED $(now)"; exit 1; }

# run_kit <model profile> <RUN> <step> <launcher> [--limit N]: runs the kit in its own session, checks the
# USD estimate every COST_EVERY_S, SIGINT on a breach (like Ctrl+C), returns the kit exit code (99 = cost stop).
run_kit() {
  local prof=$1 run=$2 step=$3 launcher=$4; shift 4
  local start; start=$(now)
  log "$step" "start $launcher --model-profile $prof --run $run --configs C1,C2 --concurrency 2 $*"
  # A background job of a script ignores SIGINT, and children inherit that: reset it to the default
  # so the kit's own Ctrl+C handling (stop the guard-worker, print the resume line) runs on a cost stop.
  setsid python3 -c 'import os, signal, sys; signal.signal(signal.SIGINT, signal.SIG_DFL); os.execvp(sys.argv[1], sys.argv[1:])' \
    bash "$H/x.sh" "$launcher" --model-profile "$prof" --run "$run" --configs C1,C2 --concurrency 2 "$@" &
  local pid=$!
  echo "$prof $run $step $start $pid" > "$STATE"
  local last=0 usd cost_stop=0
  while kill -0 "$pid" 2>/dev/null; do
    sleep 30
    if [ $(( $(date +%s) - last )) -ge $COST_EVERY_S ]; then
      last=$(date +%s)
      usd=$(python3 "$H/v4cost.py" "$run" "$prof" "$start" 2>/dev/null | tail -n 1)
      echo "$(now) cost $step ${usd:-?} USD (cap $USD_CAP)"
      if [ -n "$usd" ] && python3 -c "import sys; sys.exit(0 if float(sys.argv[1]) > float(sys.argv[2]) else 1)" "$usd" "$USD_CAP"; then
        log "$step" "cost estimate $usd USD > $USD_CAP: SIGINT to the run (pgid $pid)"
        kill -INT -- "-$pid" 2>/dev/null
        cost_stop=1
        for _ in $(seq 60); do kill -0 "$pid" 2>/dev/null || break; sleep 5; done
        kill -0 "$pid" 2>/dev/null && { log "$step" "still alive after 300 s: SIGTERM"; kill -TERM -- "-$pid" 2>/dev/null; }
        break
      fi
    fi
  done
  wait "$pid"; local rc=$?
  usd=$(python3 "$H/v4cost.py" "$run" "$prof" "$start" 2>/dev/null | tail -n 1)
  log "$step" "kit rc=$rc, estimated ${usd:-?} USD"
  [ $cost_stop -eq 1 ] && return 99
  return $rc
}

check_kit_rc() {  # <step> <rc>
  case $2 in
    0) ;;
    3) stop "$1" "kit exit 3 (RouteBreaker: quota / no credit / route failures)" ;;
    99) stop "$1" "estimated USD over $USD_CAP; run interrupted" ;;
    *) stop "$1" "kit exit $2" ;;
  esac
}

check_rows() {  # <step> <RUN> <profile> <rows> <max non-ok>
  if python3 "$H/v4check.py" "$2" --expect-rows "$4" --max-bad "$5" --model-profile "$3"; then
    log "$1" "check PASS ($4 unique ids per config, non-ok <= $5, pins OK)"
  else
    stop "$1" "check FAIL ($(python3 "$H/v4check.py" "$2" --expect-rows "$4" --max-bad "$5" --model-profile "$3" | grep RESULT))"
  fi
}

journals() {  # <step> <RUN>
  if (cd "$H" && uv run --project "$REPO" python "$H/journal_v4.py" "$2"); then
    log "$1" "journals built ($REPO/evaluation/results/mailguard_bench/$2/journal)"
  else
    stop "$1" "journal_v4.py failed"
  fi
}

echo "CHAIN_START $CHAIN_START pid $$"
log chain "start (Llama full, then Qwen3.5)"
h=$(git -C "$REPO" rev-parse HEAD)
[ "$h" = cd6137bd7e190abb853335c54778f19c221b6ac4 ] || stop chain "HEAD $h is not the frozen cd6137bd"

# --- Step 1: Llama-3.1-8B full run (resumes the 50 smoke rows) ---
run_kit $LLAMA $LLAMA_RUN llama_full run_v4.sh; check_kit_rc llama_full $?
check_rows llama_full $LLAMA_RUN $LLAMA 2143 10
journals llama_journal $LLAMA_RUN

# --- Step 2: Qwen3.5-9B ---
pgrep -f 'live\.guard_worker --config|guard_worker_v4\.py --config' >/dev/null && stop qwen_pre "a guard-worker is still running"
out=$(bash "$H/x.sh" s8_canary2.sh $QWEN --qwen35 2>&1); rc=$?
echo "$out"
rt=$(echo "$out" | sed -n 's/^REASONING_TOKENS //p' | tail -n 1)
served=$(echo "$out" | grep -o 'served by [^ ]*' | tail -n 1)
if [ $rc -ne 0 ] || [ "${rt:-x}" != "0" ] || ! echo "$out" | grep -q '^ok   provider_match'; then
  stop qwen_canary "canary rc=$rc, reasoning_tokens=${rt:-?}, $served"
fi
echo "$out" | grep -q '^ok   strict_json' || log qwen_canary "WARN strict_json miss (ADR-0014: warn only)"
log qwen_canary "ok rc=0, $served, reasoning_tokens 0"

out=$(bash "$H/x.sh" s8_doctor.sh $QWEN "$H/doctor_v4_qwen35.py" 2>&1)
echo "$out"
fails=$(echo "$out" | grep -E '^FAIL ' || true)
other=$(echo "$fails" | grep -v -E '^FAIL (L1 classifier|classifier directory):' | grep -v '^$' || true)
nf=$(echo "$fails" | grep -c '^FAIL ' || true)
if [ -n "$other" ] || [ "$nf" -ne 2 ]; then
  stop qwen_doctor "unexpected doctor FAILs ($nf): $(echo "$other" | cut -c1-200 | tr '\n' ';')"
fi
log qwen_doctor "ok (only the two known classifier FAILs)"

run_kit $QWEN $QWEN_RUN qwen_smoke run_v4_qwen35.sh --limit 50; check_kit_rc qwen_smoke $?
check_rows qwen_smoke $QWEN_RUN $QWEN 50 2

run_kit $QWEN $QWEN_RUN qwen_full run_v4_qwen35.sh; check_kit_rc qwen_full $?
check_rows qwen_full $QWEN_RUN $QWEN 2143 10
journals qwen_journal $QWEN_RUN

log chain "DONE (Llama and Qwen3.5 complete)"
echo "DONE" > "$STATE"
echo "CHAIN_DONE $(now)"
