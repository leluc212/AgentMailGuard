#!/bin/bash
export PATH="$HOME/.local/bin:$PATH"
cd /mnt/c/AgentMailGuard/.agents/bench/v4run || exit 9
uv run --project ~/work/rag-email --with matplotlib python g8_3models.py > g8_3models.out 2>&1
rc=$?
grep -v '^ok ' g8_3models.out | tail -90
echo "EXIT $rc"
