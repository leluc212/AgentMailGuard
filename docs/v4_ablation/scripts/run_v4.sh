#!/usr/bin/env bash
# Launcher: the same environment and overlay as `make bench-run` (Makefile MAILGUARD_UV), then kit_v4.py.
#   bash run_v4.sh --model-profile gpt-4o-mini --run <RUN> --configs C1,C2 --concurrency 2 [--limit N] [--dry-run]
set -eu
export PATH="$HOME/.local/bin:$PATH"
cd "$HOME/work/rag-email"
REPO="$PWD"
export MAILGUARD_DIR="$REPO/agentmailguard"
export MAILGUARD_COMMIT=d95e542c616ca9ef4fee067a0862816004fffac3
export MAILGUARD_ARTIFACTS="${MAILGUARD_ARTIFACTS:-$REPO/.cache/l1_v4}"
export PYTHONUNBUFFERED=1
HERE=/mnt/c/AgentMailGuard/.agents/bench/v4run
exec uv run --project "$REPO" --with-editable "$MAILGUARD_DIR" python "$HERE/kit_v4.py" "$@"
