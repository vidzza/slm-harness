Share of steps (%), baseline → harness

| | llama3.1_8b | mistral_7b-instruct-v0.2-q4_K_M | phi4-mini | qwen2.5_7b |
|---|---|---|---|---|
| Action not recognized | 10.5 → 2.0 | 55.1 → 32.5 | 32.9 → 9.2 | 38.3 → 2.6 |
| Action refused by the environment | 0.1 → 0.3 | 0.1 → 0.3 | 0.1 → 0.2 | 0.3 → 1.4 |
| Walked into a wall | 13.6 → 1.9 | 0.4 → 4.9 | 5.5 → 10.7 | 1.0 → 1.5 |
| Returned to a view seen in the last 6 steps | 57.9 → 35.9 | 34.9 → 14.5 | 24.6 → 27.2 | 35.0 → 23.9 |
| "go to <object>" (goal-directed move) | 4.5 → 25.9 | 22.8 → 28.9 | 1.6 → 4.9 | 11.2 → 21.2 |
| Steps taken | 3042 → 2197 | 3223 → 2098 | 3058 → 2448 | 2703 → 1819 |

Harness activity (harness run)

| | llama3.1_8b | mistral_7b-instruct-v0.2-q4_K_M | phi4-mini | qwen2.5_7b |
|---|---|---|---|---|
| Steps where an action was rejected before execution | 276 | 1257 | 933 | 290 |
| Steps still invalid after 2 retries | 2 | 685 | 210 | 34 |
| Rejected actions that were valid (false positives) | 0 | 0 | 0 | 0 |
