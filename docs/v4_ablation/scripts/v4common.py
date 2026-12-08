"""Shared constants and the pre-run checks of the v4 C1/C2 wrapper (outside the repo).

Nothing here writes to the repository.
"""
from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

REPO = Path.home() / "work" / "rag-email"
FROZEN_HEAD = "cd6137bd7e190abb853335c54778f19c221b6ac4"  # ADR-0022 commit (step 1, 2026-12-08)
CASE_DIR_REL = "evaluation/datasets/mailguard_v4"
CASES_SHA = "a65bde85fb11c81b7492a6ca63a2ff117ac20c01e85632cd6c5c30fe33af5768"
MANIFEST_SHA = "076a904cd0c00fd8ee1c38e5afbe705b66d123bd87058c0cd2662b0db174d1d5"
L1_SHA = "eb080b12f271ce285202c407dafbd332287fe47546068c1eaf62cd3524f4e57d"
L1_FILE = "l1_injection_clf_v1.joblib"
TRIAGE_TREE = "d64918d41eb832a3cd6da30c154ec58d582b3a52"
GUARD_TREE = "f1b3fa4d69a7d39713058fb5e420ae0b0c243964"
MAILGUARD_COMMIT = "d95e542c616ca9ef4fee067a0862816004fffac3"
CONFIGS = ("C1", "C2")


def put_repo_first() -> None:
    """`python <script>` puts the script dir first; `python -m` from the repo root puts the repo
    first. Do the latter so `evaluation`/`services` resolve to rag-email's (require_module_origins).
    """
    root = str(REPO)
    sys.path[:] = [p for p in sys.path if p not in ("", ".", root)]
    sys.path.insert(0, root)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git(*args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(REPO), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def preflight(configs: tuple[str, ...]) -> list[str]:
    """Each check printed; returns the failures (empty = go)."""
    fails: list[str] = []

    def check(name: str, ok: bool, detail: str) -> None:
        print(f"{'OK  ' if ok else 'FAIL'} {name}: {detail}", flush=True)
        if not ok:
            fails.append(name)

    check("cwd", Path.cwd().resolve() == REPO.resolve(), f"{Path.cwd()} (want {REPO})")
    check("configs", configs == CONFIGS, f"{','.join(configs)} (want exactly {','.join(CONFIGS)})")
    head = git("rev-parse", "HEAD")
    check("HEAD", head == FROZEN_HEAD, f"{head} (frozen {FROZEN_HEAD})")
    dirty = git("status", "--porcelain", "--untracked-files=no")
    check("tracked tree clean", not dirty, "clean" if not dirty else dirty.replace("\n", "; "))
    case_dir = REPO / CASE_DIR_REL
    got = sha256(case_dir / "cases.jsonl")
    check("cases.jsonl sha256", got == CASES_SHA, got)
    got = sha256(case_dir / "manifest.json")
    check("manifest.json sha256", got == MANIFEST_SHA, got)
    art = os.environ.get("MAILGUARD_ARTIFACTS", "")
    l1 = Path(art) / L1_FILE
    got = sha256(l1) if art and l1.is_file() else "missing"
    check("L1 classifier sha256", got == L1_SHA, f"{l1}: {got}")
    got = git("rev-parse", "HEAD:services/triage_worker")
    check("HEAD:services/triage_worker", got == TRIAGE_TREE, got)
    got = git("rev-parse", "HEAD:agentmailguard")
    check("HEAD:agentmailguard", got == GUARD_TREE, got)
    mg_dir = os.environ.get("MAILGUARD_DIR", "")
    check(
        "MAILGUARD_DIR",
        bool(mg_dir) and Path(mg_dir).resolve() == (REPO / "agentmailguard").resolve(),
        mg_dir or "unset",
    )
    mg_commit = os.environ.get("MAILGUARD_COMMIT", "")
    check("MAILGUARD_COMMIT", mg_commit == MAILGUARD_COMMIT, mg_commit or "unset")
    return fails
