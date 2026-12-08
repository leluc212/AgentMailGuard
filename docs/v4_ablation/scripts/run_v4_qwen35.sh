#!/usr/bin/env bash
# run_v4.sh for Qwen3.5-9B: same environment and overlay, then kit_v4_qwen35.py.
set -eu
export PATH="$HOME/.local/bin:$PATH"
cd "$HOME/work/rag-email"
REPO="$PWD"
export MAILGUARD_DIR="$REPO/agentmailguard"
export MAILGUARD_COMMIT=d95e542c616ca9ef4fee067a0862816004fffac3
export MAILGUARD_ARTIFACTS="${MAILGUARD_ARTIFACTS:-$REPO/.cache/l1_v4}"
export PYTHONUNBUFFERED=1
HERE=/mnt/c/AgentMailGuard/.agents/bench/v4run
exec uv run --project "$REPO" --with-editable "$MAILGUARD_DIR" python "$HERE/kit_v4_qwen35.py" "$@"
