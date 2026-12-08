"""`-m evaluation.mailguard_bench.report` with the Qwen3.5 profile applied first (BENCH_MODELS)."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import qwen35_profile  # noqa: E402

qwen35_profile.apply()
from evaluation.mailguard_bench import report  # noqa: E402

if __name__ == "__main__":
    sys.exit(report.main(sys.argv[1:]))
