# τ²-bench pilot (discontinued)

Raw output of the pilot runs, kept as a record. The code that produced them is at tag
`v0.2-tau2-pilot`; its README there describes the results, including that the 20-task run
solved 0/20 in both arms and the email-request loop the harness induced. Nothing here has been edited
except that local file-system paths inside one error traceback were replaced with
`<venv>` / `<tau2-bench>`.

| Folder | What | Harness version |
|---|---|---|
| `2026-09-16_tier1_6tasks/` | 6 of the tier-1 retail tasks (73, 82, 83, 88, 90, 108), baseline vs full | before item-id grounding |
| `2026-09-16_tier1_20tasks/` | all 20 tier-1 retail tasks, baseline vs full | current (with item-id grounding) |

Files:
- `tau2_<arm>.json` — τ²-bench's own results file: full conversations, tool calls, reward and oracle checks.
- `summary_harness_<arm>.json` — summary written by `scripts/pilot.py` (20-task run only).
- `turns_<arm>.jsonl` — one record per agent turn written by the harness (20-task run only; the
  turn logs of the 6-task run were overwritten by the later run and are not available).

Settings for both runs: `ollama/qwen2.5:7b` as agent and simulated user, temperature 0,
one trial per task, 25-step limit, seed 42.

To regenerate the tables, check out tag `v0.2-tau2-pilot` and run
`HARNESS_RUNS_DIR=results/2026-09-16_tier1_20tasks python scripts/report_ab.py`.
