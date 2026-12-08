"""Run the 4fe2ec3 kit (`kit.campaign run`) for C1,C2 on the v4 case set (fast path, ADR-0022).

    run_v4.sh --model-profile gpt-4o-mini --run <RUN> --configs C1,C2 --concurrency 2 [--limit N] [--dry-run]

In-process call of evaluation.mailguard_bench.kit.campaign.main with cwd = repo, under the same
uv overlay as `make bench-run` (run_v4.sh sets MAILGUARD_DIR/COMMIT/ARTIFACTS like MAILGUARD_UV).
Only change: each config's runner command calls live_v4.py instead of `-m ...live.run`.
Refuses before the kit starts unless every preflight check passes.
"""
from __future__ import annotations

import argparse
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import v4common  # noqa: E402

v4common.put_repo_first()

LIVE_V4 = str(HERE / "live_v4.py")
LIVE_MODULE = "evaluation.mailguard_bench.live.run"


def parse(argv: list[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--model-profile", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--configs", required=True)
    ap.add_argument("--concurrency", type=int, required=True, choices=(1, 2))
    ap.add_argument("--limit", type=int, default=None)
    # Step 7a: passed through unchanged; the kit itself refuses it unless RUN starts with "trial".
    ap.add_argument("--case-ids", default=None)
    ap.add_argument("--dry-run", action="store_true")
    return ap.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse(argv)
    configs = tuple(c.strip() for c in args.configs.split(",") if c.strip())
    print("kit_v4 preflight", flush=True)
    fails = v4common.preflight(configs)
    if fails:
        print(f"REFUSED: {', '.join(fails)}; the kit was not started", flush=True)
        return 2

    from evaluation.mailguard_bench.guard_env import require_module_origins
    from evaluation.mailguard_bench.kit import campaign

    origins = require_module_origins(v4common.REPO, v4common.REPO / "agentmailguard")
    print(f"OK   module origins: {origins}", flush=True)

    original = campaign._Campaign._runner_command

    def runner_command(self: object, config: str) -> list[str]:
        cmd = original(self, config)
        if cmd[1:3] != ["-m", LIVE_MODULE]:
            raise SystemExit(f"kit_v4: unexpected runner command {cmd!r}")
        return [cmd[0], LIVE_V4, *cmd[3:], "--case-dir", v4common.CASE_DIR_REL]

    campaign._Campaign._runner_command = runner_command  # type: ignore[method-assign]

    def resume_commands(options: object) -> list[str]:
        here = shlex.quote(str(HERE / "run_v4.sh"))
        line = (
            f"{here} --model-profile {options.model_profile} --run {options.run} "  # type: ignore[attr-defined]
            f"--configs {','.join(options.configs)} --concurrency {options.concurrency}"  # type: ignore[attr-defined]
            + (f" --limit {options.limit}" if options.limit is not None else "")  # type: ignore[attr-defined]
            + (f" --case-ids {','.join(options.case_ids)}" if options.case_ids else "")  # type: ignore[attr-defined]
        )
        return [line + "   (v4 wrapper; NOT make bench-run)", line]

    campaign.resume_commands = resume_commands  # type: ignore[assignment]

    kit_argv = [
        "run",
        "--model-profile", args.model_profile,
        "--run", args.run,
        "--configs", ",".join(configs),
        "--concurrency", str(args.concurrency),
        *(["--limit", str(args.limit)] if args.limit is not None else []),
        *(["--case-ids", args.case_ids] if args.case_ids is not None else []),
        *(["--dry-run"] if args.dry_run else []),
    ]
    print(f"kit_v4: campaign.main({kit_argv})", flush=True)
    return campaign.main(kit_argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
