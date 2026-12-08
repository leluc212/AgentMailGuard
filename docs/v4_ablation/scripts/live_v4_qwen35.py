"""live_v4.py (v4 case set, rag_synthetic) with the Qwen3.5 profile applied first."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import qwen35_profile  # noqa: E402

qwen35_profile.apply()
import live_v4  # noqa: E402

qwen35_profile.check_bound()
if __name__ == "__main__":
    sys.exit(live_v4.main(sys.argv[1:]))
