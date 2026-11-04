Share of steps (%), baseline → harness

| | gemma3_4b | gemma4_e4b | granite3.3_8b | olmo2_7b | qwen3.5_9b | qwen3_8b |
|---|---|---|---|---|---|---|
| Action not recognized | 33.0 → 1.6 | 24.3 → 0.4 | 72.3 → 33.9 | 89.1 → 10.0 | 21.7 → 4.7 | 44.9 → 4.2 |
| Action refused by the environment | 0.3 → 0.8 | 0.7 → 1.1 | 2.1 → 0.8 | 0.0 → 0.0 | 0.2 → 0.9 | 0.5 → 5.6 |
| Walked into a wall | 8.8 → 0.2 | 7.0 → 6.0 | 1.8 → 18.0 | 0.0 → 0.4 | 7.8 → 3.3 | 3.5 → 2.4 |
| Returned to a view seen in the last 6 steps | 27.2 → 34.0 | 20.0 → 34.0 | 6.3 → 30.5 | 3.0 → 21.7 | 37.1 → 32.3 | 16.4 → 33.7 |
| "go to <object>" (goal-directed move) | 11.6 → 23.7 | 12.7 → 22.8 | 20.0 → 14.3 | 1.8 → 24.6 | 7.8 → 12.3 | 6.6 → 32.4 |
| Steps taken | 739 → 506 | 600 → 447 | 679 → 643 | 787 → 521 | 591 → 576 | 592 → 552 |

Harness activity (harness run)

| | gemma3_4b | gemma4_e4b | granite3.3_8b | olmo2_7b | qwen3.5_9b | qwen3_8b |
|---|---|---|---|---|---|---|
| Steps where an action was rejected before execution | 236 | 79 | 451 | 239 | 98 | 129 |
| Steps still invalid after 2 retries | 3 | 1 | 260 | 1 | 24 | 28 |
| Rejected actions that were valid (false positives) | 0 | 0 | 0 | 0 | 0 | 0 |
