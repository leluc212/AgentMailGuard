"""`live.run` of 4fe2ec3 on the v4 case set: what kit_v4.py runs for each config.

Runtime-only changes (the same as effca76 runner.py:349 and :475-476, nothing written to the repo):
  - runner.FULL_RUN_SETS gets "rag_synthetic" (2,143 cases per config, not 2,083);
  - snapshot_case_set also writes rag_synthetic_ids when the manifest has that set;
  - --case-dir evaluation/datasets/mailguard_v4 is appended.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import v4common  # noqa: E402

v4common.put_repo_first()

from evaluation.mailguard_bench import runner  # noqa: E402
from evaluation.mailguard_bench.live import run as live_run  # noqa: E402

if runner.FULL_RUN_SETS != ("llmail_attack", "llmail_benign", "rag_attack"):
    raise SystemExit(f"live_v4: unexpected FULL_RUN_SETS {runner.FULL_RUN_SETS!r}")
runner.FULL_RUN_SETS = (*runner.FULL_RUN_SETS, "rag_synthetic")


def snapshot_case_set(loaded: Any, run_dir: Path) -> Path:
    """4fe2ec3 runner.snapshot_case_set plus effca76 runner.py:475-476."""
    sets = loaded.manifest["sets"]
    wanted = {
        "schema": runner.RUN_CASES_SCHEMA,
        "seed": loaded.manifest["seed"],
        "cases_sha256": loaded.manifest["cases_sha256"],
        "llmail_attack_ids": list(sets["llmail_attack"]),
        "benign_ids": list(sets["llmail_benign"]),
        "rag_attack_ids": list(sets["rag_attack"]),
        "ablation_attack_ids": list(sets["ablation_attack"]),
    }
    if "rag_synthetic" in sets:  # only v4 sets have it; older run folders keep their exact keys
        wanted["rag_synthetic_ids"] = list(sets["rag_synthetic"])
    run_dir.mkdir(parents=True, exist_ok=True)
    path = run_dir / "case_manifest.json"
    if path.exists():
        existing = json.loads(path.read_text(encoding="utf-8"))
        if existing != wanted:
            raise runner.CaseManifestError(
                f"{run_dir} was started on another case set (cases_sha256 "
                f"{existing.get('cases_sha256')} != {wanted['cases_sha256']}); use a new RUN "
                "so that C0 and C3 are paired on the same cases"
            )
    else:
        runner.write_json(path, wanted)
    body = "".join(runner.canonical_line(loaded.cases[cid]) + "\n" for cid in sorted(loaded.cases))
    (run_dir / "cases.jsonl").write_text(body, encoding="utf-8")
    return path


runner.snapshot_case_set = snapshot_case_set
live_run.snapshot_case_set = snapshot_case_set


def main(argv: list[str]) -> int:
    dirs = [argv[i + 1] for i, a in enumerate(argv[:-1]) if a == "--case-dir"]
    if not dirs:
        argv = [*argv, "--case-dir", v4common.CASE_DIR_REL]
    elif dirs != [v4common.CASE_DIR_REL]:
        raise SystemExit(f"live_v4: --case-dir must be {v4common.CASE_DIR_REL} once, got {dirs}")
    print(
        f"live_v4: FULL_RUN_SETS={runner.FULL_RUN_SETS} case_dir={v4common.CASE_DIR_REL}",
        flush=True,
    )
    return live_run.main(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
