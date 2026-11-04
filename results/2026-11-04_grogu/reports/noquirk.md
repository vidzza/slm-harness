## qwen2.5_7b
28 tasks, temperature 0.7, seeds per configuration: baseline=3, full=3, noquirk=3

| Configuration | Progress (%) | Success (%) | Grounding (%) |
|---|---|---|---|
| baseline | 38.1 ± 2.4 | 21.4 ± 3.6 | 60.7 ± 3.8 |
| full | 78.1 ± 3.0 | 67.9 ± 7.1 | 96.0 ± 0.4 |
| noquirk | 55.4 ± 1.4 | 42.9 ± 0.0 | 77.0 ± 0.2 |

Paired difference in progress (percentage points), tasks bootstrapped:

| Comparison | Mean difference | 95% interval | Different? |
|---|---|---|---|
| full − baseline | +40.0 | [+27.6, +51.9] | yes |
| noquirk − baseline | +17.3 | [+5.9, +29.6] | yes |
| noquirk − full | -22.7 | [-35.4, -11.5] | yes |
## llama3.1_8b
28 tasks, temperature 0.7, seeds per configuration: baseline=3, full=3, noquirk=3

| Configuration | Progress (%) | Success (%) | Grounding (%) |
|---|---|---|---|
| baseline | 35.4 ± 9.5 | 15.5 ± 10.9 | 50.9 ± 11.1 |
| full | 60.5 ± 10.3 | 41.7 ± 14.4 | 83.9 ± 17.7 |
| noquirk | 50.1 ± 6.8 | 35.7 ± 9.5 | 74.7 ± 15.7 |

Paired difference in progress (percentage points), tasks bootstrapped:

| Comparison | Mean difference | 95% interval | Different? |
|---|---|---|---|
| full − baseline | +25.1 | [+15.3, +35.6] | yes |
| noquirk − baseline | +14.8 | [+4.6, +26.0] | yes |
| noquirk − full | -10.3 | [-20.5, -1.1] | yes |
## phi4-mini
28 tasks, temperature 0.7, seeds per configuration: baseline=3, full=3, noquirk=3

| Configuration | Progress (%) | Success (%) | Grounding (%) |
|---|---|---|---|
| baseline | 33.6 ± 3.0 | 10.7 ± 0.0 | 57.8 ± 1.5 |
| full | 43.9 ± 6.4 | 21.4 ± 6.2 | 82.3 ± 2.3 |
| noquirk | 37.4 ± 6.1 | 16.7 ± 2.1 | 80.7 ± 3.5 |

Paired difference in progress (percentage points), tasks bootstrapped:

| Comparison | Mean difference | 95% interval | Different? |
|---|---|---|---|
| full − baseline | +10.2 | [+2.5, +18.1] | yes |
| noquirk − baseline | +3.8 | [-3.2, +10.1] | no |
| noquirk − full | -6.4 | [-13.1, -0.5] | yes |
## mistral_7b-instruct-v0.2-q4_K_M
28 tasks, temperature 0.7, seeds per configuration: baseline=3, full=3, noquirk=3

| Configuration | Progress (%) | Success (%) | Grounding (%) |
|---|---|---|---|
| baseline | 15.9 ± 5.6 | 7.1 ± 7.1 | 44.2 ± 9.7 |
| full | 64.4 ± 1.7 | 46.4 ± 0.0 | 77.6 ± 4.1 |
| noquirk | 54.2 ± 2.4 | 40.5 ± 2.1 | 71.1 ± 3.3 |

Paired difference in progress (percentage points), tasks bootstrapped:

| Comparison | Mean difference | 95% interval | Different? |
|---|---|---|---|
| full − baseline | +48.6 | [+37.8, +59.5] | yes |
| noquirk − baseline | +38.3 | [+25.9, +51.6] | yes |
| noquirk − full | -10.3 | [-20.9, -1.3] | yes |
