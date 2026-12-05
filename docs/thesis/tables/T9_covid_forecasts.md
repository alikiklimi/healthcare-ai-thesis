# T9. COVID-19: rolling-origin forecast accuracy of WHO weekly reported cases

Target log(1 + weekly reported cases); h = forecast horizon in weeks; rolling origin, step 1 week, at least 52 training weeks. MASE = absolute error divided by the mean absolute one-step change in that origin's training data. ΔMAE = difference in MAE (log) from the naive forecast at the same origins, with a 95% moving-block bootstrap interval (negative = better than naive). Simple exponential smoothing selected α = 1 at every origin and therefore equals naive. Forecasts of a reporting series, not of infections. Source: World Health Organization 2023 data.who.int, WHO Coronavirus (COVID-19) dashboard > More resources [Dashboard]. https://data.who.int/dashboards/covid19/more-resources

| Country | h (weeks) | Model | Origins | MAE (log) | MASE | ΔMAE vs naive [95% CI] |
|---|---|---|---|---|---|---|
| Greece | 1 | Naive | 131 | 0.181 | 0.65 | — |
| Greece | 1 | Drift | 131 | 0.206 | 0.74 | +0.025 [+0.014, +0.046] |
| Greece | 1 | Seasonal naive | 131 | 2.297 | 7.99 | +2.116 [+1.499, +2.604] |
| Greece | 1 | Simple exp. smoothing | 131 | 0.181 | 0.65 | +0.000 [+0.000, +0.000] |
| Greece | 1 | Holt (damped trend) | 131 | 0.172 | 0.62 | -0.010 [-0.020, +0.004] |
| Greece | 1 | Lagged ridge regression | 131 | 0.173 | 0.62 | -0.008 [-0.016, +0.004] |
| Greece | 2 | Naive | 130 | 0.327 | 1.17 | — |
| Greece | 2 | Drift | 130 | 0.375 | 1.34 | +0.048 [+0.023, +0.091] |
| Greece | 2 | Seasonal naive | 130 | 2.258 | 7.87 | +1.930 [+1.350, +2.418] |
| Greece | 2 | Simple exp. smoothing | 130 | 0.327 | 1.17 | +0.000 [+0.000, +0.000] |
| Greece | 2 | Holt (damped trend) | 130 | 0.320 | 1.14 | -0.007 [-0.031, +0.028] |
| Greece | 2 | Lagged ridge regression | 130 | 0.337 | 1.21 | +0.010 [-0.003, +0.035] |
| Greece | 3 | Naive | 129 | 0.440 | 1.58 | — |
| Greece | 3 | Drift | 129 | 0.519 | 1.85 | +0.079 [+0.040, +0.145] |
| Greece | 3 | Seasonal naive | 129 | 2.235 | 7.80 | +1.795 [+1.221, +2.297] |
| Greece | 3 | Simple exp. smoothing | 129 | 0.440 | 1.58 | +0.000 [+0.000, +0.000] |
| Greece | 3 | Holt (damped trend) | 129 | 0.446 | 1.60 | +0.006 [-0.024, +0.054] |
| Greece | 3 | Lagged ridge regression | 129 | 0.462 | 1.65 | +0.022 [+0.000, +0.061] |
| Greece | 4 | Naive | 128 | 0.534 | 1.91 | — |
| Greece | 4 | Drift | 128 | 0.645 | 2.30 | +0.112 [+0.046, +0.205] |
| Greece | 4 | Seasonal naive | 128 | 2.222 | 7.75 | +1.688 [+1.118, +2.184] |
| Greece | 4 | Simple exp. smoothing | 128 | 0.534 | 1.91 | +0.000 [+0.000, +0.000] |
| Greece | 4 | Holt (damped trend) | 128 | 0.565 | 2.02 | +0.032 [-0.002, +0.082] |
| Greece | 4 | Lagged ridge regression | 128 | 0.572 | 2.04 | +0.038 [+0.004, +0.096] |
| Italy | 1 | Naive | 131 | 0.207 | 0.84 | — |
| Italy | 1 | Drift | 131 | 0.218 | 0.89 | +0.011 [-0.001, +0.025] |
| Italy | 1 | Seasonal naive | 131 | 2.135 | 8.77 | +1.928 [+1.464, +2.287] |
| Italy | 1 | Simple exp. smoothing | 131 | 0.207 | 0.84 | +0.000 [+0.000, +0.000] |
| Italy | 1 | Holt (damped trend) | 131 | 0.171 | 0.69 | -0.036 [-0.058, -0.020] |
| Italy | 1 | Lagged ridge regression | 131 | 0.138 | 0.56 | -0.070 [-0.101, -0.046] |
| Italy | 2 | Naive | 130 | 0.391 | 1.59 | — |
| Italy | 2 | Drift | 130 | 0.418 | 1.70 | +0.027 [+0.003, +0.055] |
| Italy | 2 | Seasonal naive | 130 | 2.116 | 8.70 | +1.724 [+1.269, +2.100] |
| Italy | 2 | Simple exp. smoothing | 130 | 0.391 | 1.59 | +0.000 [+0.000, +0.000] |
| Italy | 2 | Holt (damped trend) | 130 | 0.340 | 1.37 | -0.051 [-0.090, -0.019] |
| Italy | 2 | Lagged ridge regression | 130 | 0.287 | 1.17 | -0.104 [-0.155, -0.063] |
| Italy | 3 | Naive | 129 | 0.553 | 2.24 | — |
| Italy | 3 | Drift | 129 | 0.597 | 2.42 | +0.044 [+0.007, +0.086] |
| Italy | 3 | Seasonal naive | 129 | 2.106 | 8.66 | +1.553 [+1.106, +1.950] |
| Italy | 3 | Simple exp. smoothing | 129 | 0.553 | 2.24 | +0.000 [+0.000, +0.000] |
| Italy | 3 | Holt (damped trend) | 129 | 0.515 | 2.08 | -0.038 [-0.096, +0.013] |
| Italy | 3 | Lagged ridge regression | 129 | 0.448 | 1.81 | -0.105 [-0.159, -0.047] |
| Italy | 4 | Naive | 128 | 0.691 | 2.80 | — |
| Italy | 4 | Drift | 128 | 0.749 | 3.03 | +0.058 [+0.007, +0.114] |
| Italy | 4 | Seasonal naive | 128 | 2.104 | 8.66 | +1.413 [+0.956, +1.862] |
| Italy | 4 | Simple exp. smoothing | 128 | 0.691 | 2.80 | +0.000 [+0.000, +0.000] |
| Italy | 4 | Holt (damped trend) | 128 | 0.681 | 2.75 | -0.010 [-0.089, +0.056] |
| Italy | 4 | Lagged ridge regression | 128 | 0.618 | 2.50 | -0.074 [-0.135, -0.009] |
| Portugal | 1 | Naive | 131 | 0.182 | 0.70 | — |
| Portugal | 1 | Drift | 131 | 0.203 | 0.77 | +0.021 [-0.009, +0.045] |
| Portugal | 1 | Seasonal naive | 131 | 2.181 | 8.61 | +2.000 [+1.283, +2.673] |
| Portugal | 1 | Simple exp. smoothing | 131 | 0.182 | 0.70 | +0.000 [+0.000, +0.000] |
| Portugal | 1 | Holt (damped trend) | 131 | 0.155 | 0.60 | -0.027 [-0.049, -0.007] |
| Portugal | 1 | Lagged ridge regression | 131 | 0.154 | 0.60 | -0.028 [-0.056, -0.000] |
| Portugal | 2 | Naive | 130 | 0.323 | 1.23 | — |
| Portugal | 2 | Drift | 130 | 0.370 | 1.40 | +0.047 [-0.015, +0.099] |
| Portugal | 2 | Seasonal naive | 130 | 2.133 | 8.46 | +1.810 [+1.118, +2.544] |
| Portugal | 2 | Simple exp. smoothing | 130 | 0.323 | 1.23 | +0.000 [+0.000, +0.000] |
| Portugal | 2 | Holt (damped trend) | 130 | 0.278 | 1.07 | -0.045 [-0.084, -0.005] |
| Portugal | 2 | Lagged ridge regression | 130 | 0.290 | 1.12 | -0.033 [-0.079, +0.020] |
| Portugal | 3 | Naive | 129 | 0.448 | 1.70 | — |
| Portugal | 3 | Drift | 129 | 0.533 | 2.01 | +0.086 [-0.009, +0.168] |
| Portugal | 3 | Seasonal naive | 129 | 2.105 | 8.37 | +1.657 [+0.956, +2.462] |
| Portugal | 3 | Simple exp. smoothing | 129 | 0.448 | 1.70 | +0.000 [+0.000, +0.000] |
| Portugal | 3 | Holt (damped trend) | 129 | 0.402 | 1.54 | -0.046 [-0.097, +0.012] |
| Portugal | 3 | Lagged ridge regression | 129 | 0.427 | 1.63 | -0.021 [-0.086, +0.044] |
| Portugal | 4 | Naive | 128 | 0.561 | 2.13 | — |
| Portugal | 4 | Drift | 128 | 0.689 | 2.58 | +0.128 [+0.002, +0.237] |
| Portugal | 4 | Seasonal naive | 128 | 2.096 | 8.34 | +1.535 [+0.828, +2.435] |
| Portugal | 4 | Simple exp. smoothing | 128 | 0.561 | 2.13 | +0.000 [+0.000, +0.000] |
| Portugal | 4 | Holt (damped trend) | 128 | 0.523 | 2.00 | -0.038 [-0.090, +0.028] |
| Portugal | 4 | Lagged ridge regression | 128 | 0.552 | 2.10 | -0.009 [-0.074, +0.052] |
| North Macedonia | 1 | Naive | 131 | 0.285 | 0.99 | — |
| North Macedonia | 1 | Drift | 131 | 0.305 | 1.06 | +0.020 [+0.009, +0.041] |
| North Macedonia | 1 | Seasonal naive | 131 | 2.381 | 8.43 | +2.096 [+1.393, +2.517] |
| North Macedonia | 1 | Simple exp. smoothing | 131 | 0.285 | 0.99 | +0.000 [+0.000, +0.000] |
| North Macedonia | 1 | Holt (damped trend) | 131 | 0.246 | 0.86 | -0.039 [-0.068, -0.011] |
| North Macedonia | 1 | Lagged ridge regression | 131 | 0.242 | 0.85 | -0.043 [-0.072, -0.011] |
| North Macedonia | 2 | Naive | 130 | 0.502 | 1.74 | — |
| North Macedonia | 2 | Drift | 130 | 0.545 | 1.89 | +0.043 [+0.019, +0.086] |
| North Macedonia | 2 | Seasonal naive | 130 | 2.342 | 8.29 | +1.840 [+1.137, +2.299] |
| North Macedonia | 2 | Simple exp. smoothing | 130 | 0.502 | 1.74 | +0.000 [+0.000, +0.000] |
| North Macedonia | 2 | Holt (damped trend) | 130 | 0.442 | 1.54 | -0.059 [-0.111, -0.014] |
| North Macedonia | 2 | Lagged ridge regression | 130 | 0.436 | 1.52 | -0.065 [-0.109, -0.020] |
| North Macedonia | 3 | Naive | 129 | 0.700 | 2.44 | — |
| North Macedonia | 3 | Drift | 129 | 0.772 | 2.68 | +0.072 [+0.030, +0.136] |
| North Macedonia | 3 | Seasonal naive | 129 | 2.305 | 8.16 | +1.606 [+0.891, +2.108] |
| North Macedonia | 3 | Simple exp. smoothing | 129 | 0.700 | 2.44 | +0.000 [+0.000, +0.000] |
| North Macedonia | 3 | Holt (damped trend) | 129 | 0.648 | 2.25 | -0.052 [-0.131, +0.016] |
| North Macedonia | 3 | Lagged ridge regression | 129 | 0.647 | 2.25 | -0.053 [-0.107, -0.005] |
| North Macedonia | 4 | Naive | 128 | 0.874 | 3.05 | — |
| North Macedonia | 4 | Drift | 128 | 0.974 | 3.39 | +0.100 [+0.040, +0.188] |
| North Macedonia | 4 | Seasonal naive | 128 | 2.278 | 8.06 | +1.404 [+0.655, +1.959] |
| North Macedonia | 4 | Simple exp. smoothing | 128 | 0.874 | 3.05 | +0.000 [+0.000, +0.000] |
| North Macedonia | 4 | Holt (damped trend) | 128 | 0.842 | 2.92 | -0.032 [-0.141, +0.060] |
| North Macedonia | 4 | Lagged ridge regression | 128 | 0.854 | 2.98 | -0.020 [-0.081, +0.041] |

Sources: `machine-learning/covid/results/who_weekly/who_weekly_report.json`
