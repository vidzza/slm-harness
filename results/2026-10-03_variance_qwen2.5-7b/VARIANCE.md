# Run-to-run variance — Qwen2.5-7B, BabyAI 28-task development subset

At temperature 0 Ollama is deterministic (a rerun of the 28-task baseline matched all 28 tasks),
so variance is measured with sampled runs: temperature 0.7, seeds 1-3. v2 = harness at commit
`3d352fb`; v3 = branch `dev-v3` (merged into main on 2026-10-03). All 9 runs passed the smoke
checks; 0 failed model calls. Several runs were slowed by the laptop sleeping on battery; this
changed wall-clock time only (see `variance.log`).

False positives (rejected actions that were valid): v2 5 across seeds, v3 0.

28 tasks, temperature 0.7, seeds per configuration: baseline=3, v2=3, v3=3, v4=3

| Configuration | Progress (%) | Success (%) | Grounding (%) |
|---|---|---|---|
| baseline | 36.9 ± 6.5 | 22.6 ± 7.4 | 58.9 ± 2.6 |
| v2 | 67.6 ± 1.5 | 54.8 ± 2.1 | 89.8 ± 1.5 |
| v3 | 70.1 ± 2.3 | 57.1 ± 3.6 | 88.8 ± 1.9 |
| v4 | 70.1 ± 5.5 | 56.0 ± 7.4 | 90.6 ± 1.7 |

Paired difference in progress (percentage points), tasks bootstrapped:

| Comparison | Mean difference | 95% interval | Different? |
|---|---|---|---|
| v2 − baseline | +30.6 | [+18.3, +43.8] | yes |
| v3 − baseline | +33.2 | [+21.2, +46.1] | yes |
| v4 − baseline | +33.2 | [+21.5, +46.1] | yes |
| v3 − v2 | +2.5 | [-1.8, +8.5] | no |
| v4 − v2 | +2.5 | [-2.2, +7.4] | no |
| v4 − v3 | +0.0 | [-4.5, +4.3] | no |

## v4 (branch `dev-v4`, not merged)

v4 changes only E: the loop note lists the actions already taken from the current view. It
does not change progress (v4 − v3: +0.0, interval [−4.5, +4.3]) and increases run-to-run
spread, so it is not merged.

## Exploration tasks

The 5 exploration-type tasks of the subset (GoToImpUnlock, GoToSeqS5R2, Open, FindObjS7,
KeyCorridorS6R3), mean progress over the 3 seeds: baseline 22.3 ± 6.8, v2 31.7 ± 2.9,
v3 40.3 ± 3.8, v4 40.3 ± 7.1. In these sampled runs the harness does not hurt exploration,
unlike the single temperature-0 run on 112 tasks (4 tasks per level), where these levels
dropped. With 5 tasks neither observation is conclusive.
