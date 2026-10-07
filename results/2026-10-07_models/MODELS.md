# Small models, baseline vs harness — BabyAI, 28 tasks

| Model | Progress base → harness (%) | Success base → harness (%) | Not recognized, base → harness (% steps) | Tasks up / down | Sign test p |
|---|---|---|---|---|---|
| Qwen2.5-7B | 36.3 → 67.9 | 25.0 → 50.0 | 31.7 → 0.8 | 17 / 2 | 0.0007 |
| Llama-3.1-8B | 24.7 → 59.5 | 7.1 → 39.3 | 11.0 → 1.9 | 15 / 0 | 6e-05 |

Reference: AgentBoard's published results on the same task ids (2023, no harness, served differently):

| Model | Progress (%) | Success (%) |
|---|---|---|
| GPT-4 | 72.9 | 60.7 |
| GPT-3.5-Turbo | 55.4 | 42.9 |
| Claude 2 | 45.5 | 35.7 |
| DeepSeek-67B | 26.8 | 17.9 |
| Llama-2-70B | 22.9 | 14.3 |

Qwen2.5-7B rows: `results/2026-09-30_babyai_qwen2.5-7b/runs/qwen_dev28_baseline` and
`qwen_dev28_full_v3` (temperature 0). Llama-3.1-8B: `runs/` in this folder (harness at
`c29a674` = v3, temperature 0, one run each; smoke check passed, 0 failed model calls,
0 valid actions rejected, 1 step left invalid after retries).

How Llama-3.1-8B changes with the harness (share of steps): primitive moves (turn, move
forward) 86% → 68%, goal-directed "go to <object>" 5% → 23%, walking into walls 13.4% →
3.4%, returning to a recently seen view 51.8% → 38.6%. Unlike Qwen2.5-7B, its baseline
rarely issues unrecognized actions (11.0% of steps vs 31.7%), so most of its gain does not
come from the "pickup" spelling correction. Components were not ablated for this model.

Phi-4-mini and Mistral-7B with the harness: not run yet (stopped 2026-10-07; to be run on
a server). Mistral-7B without harness on these tasks: 11.3% progress, 0% success
(`results/2026-09-30_babyai_qwen2.5-7b/runs/mistral_dev28_baseline`).
