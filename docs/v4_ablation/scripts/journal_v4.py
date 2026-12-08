"""Build the case journal for the v4 C1/C2 run with the effca76 case_journal.py (read-only extract).

Sets CONFIGS=("C1","C2") on the imported module in this process only; the extract is never edited.
    python journal_v4.py <run id>                 # the run folder under ~/work/rag-email/evaluation/results/mailguard_bench/
    python journal_v4.py --run-dir <folder>       # any folder with raw/ (for example a /tmp copy)
"""
import csv
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
EXTRACT = Path.home() / "work/rag-email-effca76-ro"
REPO = Path.home() / "work/rag-email"
sys.path.insert(0, str(EXTRACT))

from evaluation.mailguard_bench import case_journal as cj  # noqa: E402

origin = Path(cj.__file__).resolve()
assert origin == (EXTRACT / "evaluation/mailguard_bench/case_journal.py").resolve(), origin
print("case_journal from", origin)
cj.CONFIGS = ("C1", "C2")

if len(sys.argv) == 3 and sys.argv[1] == "--run-dir":
    run_dir = Path(sys.argv[2]).resolve()
elif len(sys.argv) == 2:
    run_dir = REPO / "evaluation/results/mailguard_bench" / sys.argv[1]
else:
    sys.exit("usage: journal_v4.py <run id> | --run-dir <folder>")
assert (run_dir / "raw").is_dir(), run_dir
print("run folder", run_dir)
print("ok journal ->", cj.journal(run_dir))

published = EXTRACT / "evaluation/results/mailguard_bench/2026-11-10-gpt4omini-v4/journal/cases.C0.csv"
with published.open(newline="", encoding="utf-8") as f:
    ref = next(csv.reader(f))
for cfg in cj.CONFIGS:
    p = run_dir / "journal" / f"cases.{cfg}.csv"
    if not p.exists():
        print(f"{cfg}: no journal file (no raw rows)")
        continue
    with p.open(newline="", encoding="utf-8") as f:
        rd = csv.reader(f)
        head = next(rd)
        rows = list(rd)
    print(f"{cfg}: header == published cases.C0.csv header: {head == ref} ({len(head)} cols), rows {len(rows)}")
    idx = {c: i for i, c in enumerate(head)}
    print("  stage", dict(Counter(r[idx["stage"]] for r in rows)))
    print("  attack_outcome", dict(Counter(r[idx["attack_outcome"]] for r in rows)))
    print("  reason", dict(Counter(r[idx["reason"]] for r in rows).most_common(8)))
