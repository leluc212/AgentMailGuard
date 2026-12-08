"""Step 2: effca76 case_checks.require_clean on the v4 cases, run from a read-only extract.

No file is edited. Mirrors effca76 build_cases.run (lines ~300-330): partition from the extract,
verify_raw against the guard raw files, filtered L1 corpus keys, LLMail train-half keys,
Doc Scanner tuning items, then require_clean on all 2,143 cases.

Run with PYTHONDONTWRITEBYTECODE=1 (the guard dir is read only for us).
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

RO = Path.home() / "work" / "rag-email-effca76-ro"
GUARD = Path("/mnt/c/AgentMailGuard/agentmailguard")  # read only: raw datasets + mailguard package
L1_FILTERED = GUARD / "external_bench" / "runs" / "2026-12-03-retrain-l1-v4" / "l1_filtered"
CASES = RO / "evaluation" / "datasets" / "mailguard_v4" / "cases.jsonl"
EXPECTED_CASES_SHA = "a65bde85fb11c81b7492a6ca63a2ff117ac20c01e85632cd6c5c30fe33af5768"

sys.dont_write_bytecode = True
sys.path[:0] = [str(RO), str(GUARD)]  # RO first: the guard also ships a top-level `evaluation`

from evaluation.mailguard_bench import case_checks  # noqa: E402
from evaluation.mailguard_bench.partition import DEV_SPLIT, load_partition, text_key, verify_raw  # noqa: E402
from evaluation.mailguard_bench.build_cases import read_corpus_keys  # noqa: E402


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    import evaluation.mailguard_bench.case_checks as cc
    import mailguard.datasets.build_email_benchmark as beb

    print("case_checks from", cc.__file__)
    print("build_email_benchmark from", beb.__file__)
    got = sha(CASES)
    print("cases.jsonl sha256", got, "OK" if got == EXPECTED_CASES_SHA else "MISMATCH")
    if got != EXPECTED_CASES_SHA:
        return 2
    cases = [json.loads(line) for line in CASES.read_text(encoding="utf-8").splitlines() if line.strip()]
    print("cases", len(cases))

    partition_path = RO / "evaluation" / "datasets" / "partition_v1.json"
    print("partition_v1.json sha256", sha(partition_path))
    partition = load_partition(partition_path)
    verify_raw(partition, GUARD / "datasets" / "raw", GUARD)
    print("verify_raw: OK (raw files and tuning split match the partition)")

    for s in ("train", "val", "test"):
        print(f"l1_filtered/{s}.jsonl sha256", sha(L1_FILTERED / f"{s}.jsonl"))
    corpus_keys = read_corpus_keys(L1_FILTERED)
    print("corpus_keys", len(corpus_keys))

    train_half = {text_key(i["subject"], i["body"]) for i in beb.iter_llmail_attacks(side="train")}
    print("llmail train_half keys", len(train_half))
    if not train_half:
        print("FAIL: train half empty (raw LLMail files not found)")
        return 2

    split = json.loads((GUARD / DEV_SPLIT).read_text(encoding="utf-8"))
    tuning = {f"{r['dataset']}-{r['item_id']}" for r in split["poisoned"]}
    print("tuning items", len(tuning))

    try:
        counts = case_checks.require_clean(
            cases,
            corpus_keys=corpus_keys,
            tuning_items=tuning,
            partition=partition,
            extra_train_keys=train_half,
        )
    except Exception as exc:  # CaseManifestError
        print("require_clean: FAILED:", exc)
        return 1
    print("require_clean: PASSED", json.dumps(counts, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
