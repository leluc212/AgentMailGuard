# v4 ablation C1/C2: wrapper and analysis scripts (ADR-0022)

These are the as-run versions of the scripts that produced and analysed the three C1/C2 runs
`evaluation/results/mailguard_bench/2026-12-08-{gpt4omini,llama31,qwen35-9b}-v4-c1c2-eb080b12/`.
They ran from a folder outside the repository. They are published unchanged, so their hard-coded paths are the
original ones:

- WSL clone of this repository at `~/work/rag-email`, branch `bench/v4-ablation`, frozen HEAD
  `cd6137bd7e190abb853335c54778f19c221b6ac4`.
- Read-only extract of `dataset-branch` @ `effca76` at `~/work/rag-email-effca76-ro`
  (`git archive effca76 | tar -x`, then `chmod -R a-w`).
- Script folder `/mnt/c/AgentMailGuard/.agents/bench/v4run` (the folder these files were copied from).
- `uv` in `~/.local/bin`; L1 classifier `eb080b12…` in `$MAILGUARD_ARTIFACTS` (default `.cache/l1_v4`).

To rerun, put the files back in such a folder or edit the path constants (`HERE`, `H`, `REPO`, the extract path)
first. The preflight in `v4common.py` refuses to start unless HEAD is `cd6137b` and the tracked tree is clean, so a
run on a later commit needs that pin updated first.

## Run wrappers

| file | what it does |
|---|---|
| `run_v4.sh` | Launcher. Sets the same environment as `make bench-run` (MAILGUARD_DIR, MAILGUARD_COMMIT, MAILGUARD_ARTIFACTS) and runs `kit_v4.py` under `uv run`. |
| `v4common.py` | Constants and `preflight()`: configs exactly C1,C2, HEAD = cd6137b, clean tree, case-set and classifier sha256, triage and guard tree hashes. |
| `kit_v4.py` | Runs the 4fe2ec3 kit (`kit.campaign run`) in-process after the preflight. Replaces each config's `-m …live.run` command with `live_v4.py`. |
| `live_v4.py` | `live.run` on the v4 case set: adds `rag_synthetic` to the full-run sets, records `rag_synthetic_ids` in the case snapshot, passes `--case-dir evaluation/datasets/mailguard_v4`. |
| `qwen35_profile.py` | Loads the effca76 `qwen3.5-9b-openrouter` profile and `guard_models.yaml` from the read-only extract into this process, with checks against git blobs and the published run. |
| `run_v4_qwen35.sh`, `kit_v4_qwen35.py`, `live_v4_qwen35.py`, `guard_worker_v4.py`, `report_v4_qwen35.py`, `doctor_v4_qwen35.py` | The same kit, live runner, guard-worker, report and doctor with the Qwen3.5 profile applied first. |
| `canary_v4.py` | OpenRouter canary using the effca76 `openrouter_canary.py` text (the 4fe2ec3 canary fails on gzip responses). `--qwen35` for Qwen3.5-9B. |
| `check_clean_v4.py` | Leak check: effca76 `case_checks.require_clean` on the 2,143 cases, from the read-only extract. |
| `journal_v4.py` | Per-case journals (`journal/`) of a run folder with the effca76 `case_journal.py`, configs C1,C2. |
| `chain_llama_qwen.sh` | Detached chain: Llama-3.1-8B full run, checks, journal; then Qwen3.5-9B canary, doctor, smoke, full run, checks, journal. Stops on any failed check or a cost estimate above 12 USD. |
| `v4check.py` | Checks a run folder: unique ids per config, non-ok rows, classifier/case/guard pins, provider routing. |
| `v4cost.py` | USD estimate of a run from raw rows and the saved service logs. |
| `x.sh` | Runs a script from the folder with CRs stripped. |
| `progress.sh`, `chain_progress.sh` | Read-only progress of the gpt-4o-mini run and of the chain. |

## Analysis

| file | what it does |
|---|---|
| `g7_progression.py` | gpt-4o-mini C0→C1→C2→C3: tables, 15 verdicts, figures (`results_gpt4omini.md`). |
| `g8_3models.py` | The same for 3 models: five charts, verdicts, supplementary verdicts and `results_3models.md`. |
| `run_g8.sh` | Runs `g8_3models.py` under `uv run --with matplotlib`. |

Outputs are in `docs/v4_ablation/` and `paper/figures/v4_progression/`. The analysis scripts make no model or API
call.

## Rerun

```bash
# full C1,C2 run for one cloud model (resumes a run folder that already has rows)
bash run_v4.sh --model-profile gpt-4o-mini --run <RUN> --configs C1,C2 --concurrency 2 [--limit 50] [--dry-run]
bash run_v4.sh --model-profile llama-3.1-8b-openrouter --run <RUN> --configs C1,C2 --concurrency 2
bash run_v4_qwen35.sh --model-profile qwen3.5-9b-openrouter --run <RUN> --configs C1,C2 --concurrency 2
uv run --project ~/work/rag-email python journal_v4.py <RUN>

# charts, verdicts and results_3models.md
bash run_g8.sh
```

The run needs `.env` with `BENCH_OPENAI_API_KEY`, `BENCH_OPENROUTER_API_KEY` and `EMBEDDING__API_KEY` set in the
clone. No key is stored in these scripts.
