28 tasks, temperature 0.7, seeds per configuration: baseline=3, full=3, minus_T=3, minus_L=3, minus_C=3, minus_S=3, minus_E=3

| Configuration | Progress (%) | Success (%) | Grounding (%) |
|---|---|---|---|
| baseline | 35.4 ± 9.5 | 15.5 ± 10.9 | 50.9 ± 11.1 |
| full | 60.5 ± 10.3 | 41.7 ± 14.4 | 83.9 ± 17.7 |
| minus_T | 30.0 ± 15.0 | 11.9 ± 10.9 | 41.5 ± 15.9 |
| minus_L | 60.6 ± 9.7 | 41.7 ± 9.0 | 80.5 ± 18.9 |
| minus_C | 58.7 ± 2.7 | 33.3 ± 7.4 | 79.9 ± 2.3 |
| minus_S | 49.2 ± 2.7 | 31.0 ± 7.4 | 86.7 ± 13.8 |
| minus_E | 51.2 ± 5.8 | 32.1 ± 6.2 | 86.7 ± 19.9 |

Paired difference in progress (percentage points), tasks bootstrapped:

| Comparison | Mean difference | 95% interval | Different? |
|---|---|---|---|
| full − baseline | +25.1 | [+15.3, +35.6] | yes |
| minus_T − baseline | -5.4 | [-12.4, +1.5] | no |
| minus_L − baseline | +25.2 | [+16.1, +34.7] | yes |
| minus_C − baseline | +23.3 | [+16.4, +30.3] | yes |
| minus_S − baseline | +13.9 | [+6.1, +22.1] | yes |
| minus_E − baseline | +15.8 | [+7.3, +24.9] | yes |
| minus_T − full | -30.5 | [-40.5, -21.2] | yes |
| minus_L − full | +0.1 | [-5.1, +5.4] | no |
| minus_C − full | -1.8 | [-9.5, +5.5] | no |
| minus_S − full | -11.2 | [-19.2, -4.0] | yes |
| minus_E − full | -9.3 | [-14.4, -4.3] | yes |
| minus_L − minus_T | +30.6 | [+21.7, +40.5] | yes |
| minus_C − minus_T | +28.7 | [+19.9, +38.4] | yes |
| minus_S − minus_T | +19.3 | [+10.4, +29.2] | yes |
| minus_E − minus_T | +21.2 | [+13.1, +29.9] | yes |
| minus_C − minus_L | -1.9 | [-8.4, +5.1] | no |
| minus_S − minus_L | -11.3 | [-18.6, -5.3] | yes |
| minus_E − minus_L | -9.4 | [-15.1, -3.4] | yes |
| minus_S − minus_C | -9.4 | [-16.2, -3.3] | yes |
| minus_E − minus_C | -7.5 | [-15.1, +0.2] | no |
| minus_E − minus_S | +1.9 | [-6.0, +10.4] | no |
