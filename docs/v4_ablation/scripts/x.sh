#!/usr/bin/env bash
# Run a v4run/ shell script with CRs stripped: bash x.sh <script> [args]  (stdout/stderr unchanged)
H=/mnt/c/AgentMailGuard/.agents/bench/v4run
s="$1"; shift
t=$(mktemp /tmp/v4run.XXXXXX.sh)
tr -d '\r' < "$H/$s" > "$t"
bash "$t" "$@"
rc=$?
rm -f "$t"
exit $rc
