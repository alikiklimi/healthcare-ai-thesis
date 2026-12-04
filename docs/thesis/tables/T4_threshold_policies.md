# T4. Diabetes: decision rules for the CV-selected model (test)

Thresholds were chosen on out-of-fold development scores, then applied once to the test rows. The recall ≥ 0.80 rule targets 0.80 on development data; test recall can differ, especially on small test sets. Research prototype; model scores, not clinical risk. Not for diagnosis.

| Dataset | Model | Rule | Threshold | Recall [95% CI] | Specificity [95% CI] | Precision [95% CI] | F1 [95% CI] |
|---|---|---|---|---|---|---|---|
| CDC BRFSS 2015 | Hist. gradient boosting | Default rule | predict | 0.160 [0.151, 0.169] | 0.982 [0.980, 0.983] | 0.584 [0.562, 0.605] | 0.251 [0.239, 0.263] |
| CDC BRFSS 2015 | Hist. gradient boosting | Max F1 | 0.2393 | 0.603 [0.592, 0.614] | 0.844 [0.840, 0.847] | 0.385 [0.376, 0.394] | 0.469 [0.460, 0.479] |
| CDC BRFSS 2015 | Hist. gradient boosting | Recall ≥ 0.80 | 0.1345 | 0.802 [0.793, 0.811] | 0.698 [0.694, 0.703] | 0.301 [0.295, 0.308] | 0.438 [0.430, 0.446] |
| Early Stage | SVM (RBF) | Default rule | predict | 0.844 [0.667, 0.977] | 0.975 [0.870, 1.000] | 0.982 [0.936, 1.000] | 0.908 [0.793, 0.983] |
| Early Stage | SVM (RBF) | Max F1 | 0.2356 | 0.797 [0.609, 0.946] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.887 [0.757, 0.972] |
| Early Stage | SVM (RBF) | Recall ≥ 0.80 | 0.7002 | 0.688 [0.491, 0.857] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.815 [0.659, 0.923] |
| Pima | Logistic regression | Default rule | predict | 0.704 [0.571, 0.820] | 0.740 [0.647, 0.821] | 0.594 [0.470, 0.709] | 0.644 [0.529, 0.737] |
| Pima | Logistic regression | Max F1 | 0.4917 | 0.704 [0.571, 0.820] | 0.720 [0.628, 0.806] | 0.576 [0.449, 0.694] | 0.633 [0.519, 0.726] |
| Pima | Logistic regression | Recall ≥ 0.80 | 0.4456 | 0.741 [0.617, 0.857] | 0.660 [0.570, 0.753] | 0.541 [0.425, 0.652] | 0.625 [0.517, 0.719] |

Sources: `machine-learning/diabetes/results/cdc_binary/final_test_seed20261130.json`, `machine-learning/diabetes/results/early_stage/final_test_seed20261130.json`, `machine-learning/diabetes/results/pima/final_test_seed20261130.json`
