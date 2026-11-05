Share of steps (%), baseline → harness

| | gemma3_4b | gemma4_e4b | granite3.3_8b | llama3.1_8b | mistral_7b-instruct-v0.2-q4_K_M | olmo2_7b | phi4-mini | qwen2.5_7b | qwen3.5_9b | qwen3_8b |
|---|---|---|---|---|---|---|---|---|---|---|
| Action not recognized | 29.0 → 2.7 | 27.1 → 1.3 | 69.9 → 36.7 | 10.5 → 2.0 | 55.1 → 32.5 | 87.8 → 10.0 | 32.9 → 9.2 | 38.3 → 2.6 | 16.4 → 7.9 | 51.5 → 3.8 |
| Action refused by the environment | 1.8 → 0.6 | 0.8 → 1.2 | 1.8 → 1.1 | 0.1 → 0.3 | 0.1 → 0.3 | 0.1 → 0.9 | 0.1 → 0.2 | 0.3 → 1.4 | 0.6 → 1.2 | 1.3 → 12.5 |
| Walked into a wall | 6.7 → 0.2 | 6.6 → 4.0 | 1.5 → 9.5 | 13.6 → 1.9 | 0.4 → 4.9 | 0.2 → 0.3 | 5.5 → 10.7 | 1.0 → 1.5 | 9.7 → 2.2 | 2.4 → 1.4 |
| Returned to a view seen in the last 6 steps | 30.4 → 29.9 | 22.4 → 32.6 | 7.8 → 24.2 | 57.9 → 35.9 | 34.9 → 14.5 | 3.2 → 20.0 | 24.6 → 27.2 | 35.0 → 23.9 | 46.5 → 29.8 | 11.8 → 33.7 |
| "go to <object>" (goal-directed move) | 10.6 → 25.8 | 17.4 → 29.5 | 19.5 → 17.5 | 4.5 → 25.9 | 22.8 → 28.9 | 1.5 → 26.5 | 1.6 → 4.9 | 11.2 → 21.2 | 5.3 → 17.2 | 12.7 → 34.4 |
| Steps taken | 2807 → 2140 | 2397 → 1977 | 2758 → 2364 | 3042 → 2197 | 3223 → 2098 | 3027 → 2146 | 3058 → 2448 | 2703 → 1819 | 2539 → 2071 | 2389 → 1906 |

Harness activity (harness run)

| | gemma3_4b | gemma4_e4b | granite3.3_8b | llama3.1_8b | mistral_7b-instruct-v0.2-q4_K_M | olmo2_7b | phi4-mini | qwen2.5_7b | qwen3.5_9b | qwen3_8b |
|---|---|---|---|---|---|---|---|---|---|---|
| Steps where an action was rejected before execution | 936 | 394 | 1673 | 276 | 1257 | 988 | 933 | 290 | 584 | 527 |
| Steps still invalid after 2 retries | 9 | 2 | 1101 | 2 | 685 | 14 | 210 | 34 | 154 | 150 |
| Rejected actions that were valid (false positives) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
