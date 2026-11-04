28 tasks, temperature 0.7, seeds per configuration: baseline=3, full=3, minus_T=3, minus_L=3, minus_C=3, minus_S=3, minus_E=3

| Configuration | Progress (%) | Success (%) | Grounding (%) |
|---|---|---|---|
| baseline | 38.1 ± 2.4 | 21.4 ± 3.6 | 60.7 ± 3.8 |
| full | 78.1 ± 3.0 | 67.9 ± 7.1 | 96.0 ± 0.4 |
| minus_T | 57.0 ± 2.0 | 46.4 ± 3.6 | 75.8 ± 1.3 |
| minus_L | 71.9 ± 2.6 | 58.3 ± 4.1 | 85.2 ± 1.9 |
| minus_C | 73.6 ± 6.4 | 56.0 ± 5.5 | 90.7 ± 1.3 |
| minus_S | 62.9 ± 3.1 | 50.0 ± 3.6 | 93.3 ± 1.0 |
| minus_E | 75.3 ± 4.5 | 66.7 ± 4.1 | 98.0 ± 0.3 |

Paired difference in progress (percentage points), tasks bootstrapped:

| Comparison | Mean difference | 95% interval | Different? |
|---|---|---|---|
| full − baseline | +40.0 | [+27.6, +51.9] | yes |
| minus_T − baseline | +18.9 | [+7.4, +31.0] | yes |
| minus_L − baseline | +33.8 | [+21.4, +45.7] | yes |
| minus_C − baseline | +35.5 | [+23.7, +46.8] | yes |
| minus_S − baseline | +24.8 | [+12.8, +37.3] | yes |
| minus_E − baseline | +37.2 | [+25.5, +49.1] | yes |
| minus_T − full | -21.1 | [-34.3, -8.9] | yes |
| minus_L − full | -6.2 | [-16.2, +3.1] | no |
| minus_C − full | -4.5 | [-12.4, +3.2] | no |
| minus_S − full | -15.1 | [-24.7, -6.6] | yes |
| minus_E − full | -2.8 | [-11.2, +5.1] | no |
| minus_L − minus_T | +14.9 | [+5.1, +26.6] | yes |
| minus_C − minus_T | +16.6 | [+5.2, +28.3] | yes |
| minus_S − minus_T | +6.0 | [-6.6, +20.3] | no |
| minus_E − minus_T | +18.3 | [+5.4, +32.0] | yes |
| minus_C − minus_L | +1.7 | [-8.2, +11.8] | no |
| minus_S − minus_L | -9.0 | [-18.9, +2.0] | no |
| minus_E − minus_L | +3.4 | [-3.7, +11.1] | no |
| minus_S − minus_C | -10.7 | [-19.9, -1.3] | yes |
| minus_E − minus_C | +1.7 | [-8.1, +11.1] | no |
| minus_E − minus_S | +12.3 | [+1.0, +23.6] | yes |
