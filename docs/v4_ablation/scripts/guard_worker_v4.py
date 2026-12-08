"""The 4fe2ec3 guard-worker (`-m evaluation.mailguard_bench.live.guard_worker`) with the Qwen3.5 profile
applied first (qwen35_profile.apply). The file name contains "guard_worker", the marker live.run and
the guard-worker itself look for in /proc/<pid>/cmdline.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import qwen35_profile  # noqa: E402

qwen35_profile.apply()
from evaluation.mailguard_bench.live import guard_worker  # noqa: E402

qwen35_profile.check_bound()
if __name__ == "__main__":
    sys.exit(guard_worker.main(sys.argv[1:]))
