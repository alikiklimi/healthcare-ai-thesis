# T2. Diabetes: one-time test results (D5)

Each model refit on development rows and scored once on the held-out test rows. 95% percentile bootstrap intervals (2000 resamples; cluster resampling over duplicate groups for Early Stage). ★ = model selected by development CV (PR-AUC), chosen before the test. CV PR-AUC is the development estimate used for that choice. Brier and ECE are for probability scores only. Pima is not confirmatory (its test rows were seen in Experiment 0). Research prototype; model scores, not clinical risk. Not for diagnosis.

| Dataset | Model | CV PR-AUC | Test PR-AUC [95% CI] | Test ROC-AUC [95% CI] | Brier [95% CI] | ECE |
|---|---|---|---|---|---|---|
| CDC BRFSS 2015 | Dummy (class prior) | — | 0.139 [0.136, 0.142] | 0.500 [0.500, 0.500] | 0.120 [0.118, 0.122] | 0.000 |
| CDC BRFSS 2015 | Logistic regression | 0.404 | 0.406 [0.395, 0.418] | 0.822 [0.817, 0.827] | 0.099 [0.097, 0.101] | 0.012 |
| CDC BRFSS 2015 | Decision tree | 0.402 | 0.398 [0.387, 0.410] | 0.815 [0.811, 0.820] | 0.182 [0.180, 0.184] | 0.244 |
| CDC BRFSS 2015 | Random forest | 0.429 | 0.430 [0.418, 0.442] | 0.827 [0.822, 0.832] | 0.097 [0.095, 0.099] | 0.007 |
| CDC BRFSS 2015 | Hist. gradient boosting ★ | 0.432 | 0.433 [0.421, 0.445] | 0.829 [0.824, 0.834] | 0.097 [0.095, 0.099] | 0.003 |
| CDC BRFSS 2015 | SVM (RBF) | 0.404 | 0.406 [0.395, 0.418] | 0.822 [0.817, 0.827] | — | — |
| CDC BRFSS 2015 | MLP | 0.427 | 0.430 [0.419, 0.443] | 0.829 [0.824, 0.834] | 0.097 [0.095, 0.099] | 0.006 |
| Early Stage | Dummy (class prior) | — | 0.615 [0.405, 0.835] | 0.500 [0.500, 0.500] | 0.237 [0.186, 0.285] | 0.000 |
| Early Stage | Logistic regression | 0.977 | 0.973 [0.924, 0.999] | 0.957 [0.853, 0.998] | 0.091 [0.044, 0.148] | 0.116 |
| Early Stage | Decision tree | 0.915 | 0.971 [0.925, 0.997] | 0.958 [0.871, 0.997] | 0.094 [0.043, 0.165] | 0.110 |
| Early Stage | Random forest | 0.986 | 0.988 [0.958, 1.000] | 0.980 [0.914, 1.000] | 0.075 [0.023, 0.158] | 0.109 |
| Early Stage | Hist. gradient boosting | 0.983 | 0.981 [0.942, 1.000] | 0.968 [0.876, 1.000] | 0.108 [0.024, 0.235] | 0.118 |
| Early Stage | SVM (RBF) ★ | 0.990 | 0.981 [0.941, 1.000] | 0.966 [0.866, 1.000] | — | — |
| Early Stage | MLP | 0.926 | 0.953 [0.879, 0.997] | 0.927 [0.770, 0.994] | 0.120 [0.063, 0.194] | 0.188 |
| Pima | Dummy (class prior) | — | 0.351 [0.279, 0.422] | 0.500 [0.500, 0.500] | 0.228 [0.206, 0.249] | 0.002 |
| Pima | Logistic regression ★ | 0.732 | 0.672 [0.541, 0.802] | 0.808 [0.735, 0.873] | 0.182 [0.147, 0.218] | 0.128 |
| Pima | Decision tree | 0.665 | 0.639 [0.514, 0.781] | 0.800 [0.726, 0.872] | 0.195 [0.147, 0.242] | 0.149 |
| Pima | Random forest | 0.709 | 0.743 [0.622, 0.844] | 0.834 [0.768, 0.894] | 0.156 [0.129, 0.183] | 0.065 |
| Pima | Hist. gradient boosting | 0.695 | 0.691 [0.564, 0.828] | 0.814 [0.741, 0.880] | 0.192 [0.144, 0.240] | 0.156 |
| Pima | SVM (RBF) | 0.723 | 0.703 [0.576, 0.819] | 0.818 [0.745, 0.880] | — | — |
| Pima | MLP | 0.678 | 0.706 [0.573, 0.831] | 0.837 [0.769, 0.897] | 0.159 [0.128, 0.190] | 0.062 |

Sources: `machine-learning/diabetes/results/cdc_binary/final_test_seed20261130.json`, `machine-learning/diabetes/results/early_stage/final_test_seed20261130.json`, `machine-learning/diabetes/results/pima/final_test_seed20261130.json`
