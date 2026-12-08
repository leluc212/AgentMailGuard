"""kit_v4.py for Qwen3.5-9B: the profile applied in this process, and every subprocess that resolves
profiles started through a wrapper that applies it too:
  live.run      -> live_v4_qwen35.py   (kit_v4.LIVE_V4)
  guard_worker  -> guard_worker_v4.py  (_Campaign._worker_command)
  report        -> report_v4_qwen35.py (campaign.report_commands)
    run_v4.sh-like launcher: run_v4_qwen35.sh --model-profile qwen3.5-9b-openrouter --run RUN --configs C1,C2 --concurrency 2 [...]
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import qwen35_profile  # noqa: E402

qwen35_profile.apply()
import kit_v4  # noqa: E402
from evaluation.mailguard_bench.kit import campaign  # noqa: E402

qwen35_profile.check_bound()
kit_v4.LIVE_V4 = str(HERE / "live_v4_qwen35.py")
GW_MODULE = "evaluation.mailguard_bench.live.guard_worker"
REPORT_MODULE = "evaluation.mailguard_bench.report"

_orig_worker = campaign._Campaign._worker_command


def worker_command(self: object, config: str) -> list[str]:
    cmd = _orig_worker(self, config)
    if cmd[1:3] != ["-m", GW_MODULE]:
        raise SystemExit(f"kit_v4_qwen35: unexpected worker command {cmd!r}")
    return [cmd[0], str(HERE / "guard_worker_v4.py"), *cmd[3:]]


campaign._Campaign._worker_command = worker_command  # type: ignore[method-assign]

_orig_reports = campaign.report_commands


def report_commands(ctx, run_dir, reader):  # type: ignore[no-untyped-def]
    out = []
    for cmd in _orig_reports(ctx, run_dir, reader):
        if cmd[1:3] == ["-m", REPORT_MODULE]:
            cmd = [cmd[0], str(HERE / "report_v4_qwen35.py"), *cmd[3:]]
        elif cmd[1:2] == ["-m"]:
            raise SystemExit(f"kit_v4_qwen35: unexpected report command {cmd!r}")
        out.append(cmd)
    return out


campaign.report_commands = report_commands  # type: ignore[assignment]

if __name__ == "__main__":
    if "--model-profile" not in sys.argv or sys.argv[sys.argv.index("--model-profile") + 1] != qwen35_profile.NAME:
        raise SystemExit(f"kit_v4_qwen35: --model-profile must be {qwen35_profile.NAME}")
    sys.exit(kit_v4.main(sys.argv[1:]))
