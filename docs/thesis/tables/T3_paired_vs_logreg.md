# T3. Diabetes: paired differences against logistic regression (test)

Model minus logistic regression on the same bootstrap resamples (95% interval). An interval containing 0 means the test set does not distinguish the two models; it does not mean they are equivalent.

| Dataset | Model | Metric | Difference vs logreg [95% CI] | Interval excludes 0 |
|---|---|---|---|---|
| CDC BRFSS 2015 | Decision tree | PR-AUC | -0.007 [-0.014, -0.001] | yes |
| CDC BRFSS 2015 | Decision tree | ROC-AUC | -0.006 [-0.009, -0.004] | yes |
| CDC BRFSS 2015 | Random forest | PR-AUC | +0.024 [+0.018, +0.030] | yes |
| CDC BRFSS 2015 | Random forest | ROC-AUC | +0.005 [+0.004, +0.007] | yes |
| CDC BRFSS 2015 | Hist. gradient boosting | PR-AUC | +0.027 [+0.021, +0.032] | yes |
| CDC BRFSS 2015 | Hist. gradient boosting | ROC-AUC | +0.008 [+0.006, +0.009] | yes |
| CDC BRFSS 2015 | SVM (RBF) | PR-AUC | +0.000 [-0.001, +0.002] | no |
| CDC BRFSS 2015 | SVM (RBF) | ROC-AUC | +0.001 [+0.000, +0.001] | yes |
| CDC BRFSS 2015 | MLP | PR-AUC | +0.025 [+0.019, +0.030] | yes |
| CDC BRFSS 2015 | MLP | ROC-AUC | +0.007 [+0.005, +0.008] | yes |
| Early Stage | Decision tree | PR-AUC | -0.002 [-0.038, +0.038] | no |
| Early Stage | Decision tree | ROC-AUC | +0.001 [-0.065, +0.085] | no |
| Early Stage | Random forest | PR-AUC | +0.015 [-0.000, +0.044] | no |
| Early Stage | Random forest | ROC-AUC | +0.023 [-0.002, +0.084] | no |
| Early Stage | Hist. gradient boosting | PR-AUC | +0.008 [-0.011, +0.035] | no |
| Early Stage | Hist. gradient boosting | ROC-AUC | +0.011 [-0.027, +0.062] | no |
| Early Stage | SVM (RBF) | PR-AUC | +0.007 [-0.015, +0.037] | no |
| Early Stage | SVM (RBF) | ROC-AUC | +0.009 [-0.043, +0.066] | no |
| Early Stage | MLP | PR-AUC | -0.020 [-0.061, +0.006] | no |
| Early Stage | MLP | ROC-AUC | -0.030 [-0.119, +0.016] | no |
| Pima | Decision tree | PR-AUC | -0.032 [-0.124, +0.057] | no |
| Pima | Decision tree | ROC-AUC | -0.009 [-0.070, +0.052] | no |
| Pima | Random forest | PR-AUC | +0.071 [+0.006, +0.130] | yes |
| Pima | Random forest | ROC-AUC | +0.026 [-0.013, +0.067] | no |
| Pima | Hist. gradient boosting | PR-AUC | +0.019 [-0.042, +0.091] | no |
| Pima | Hist. gradient boosting | ROC-AUC | +0.005 [-0.043, +0.059] | no |
| Pima | SVM (RBF) | PR-AUC | +0.031 [-0.052, +0.118] | no |
| Pima | SVM (RBF) | ROC-AUC | +0.009 [-0.022, +0.040] | no |
| Pima | MLP | PR-AUC | +0.034 [+0.005, +0.067] | yes |
| Pima | MLP | ROC-AUC | +0.028 [+0.005, +0.056] | yes |

Sources: `machine-learning/diabetes/results/cdc_binary/final_test_seed20261130.json`, `machine-learning/diabetes/results/early_stage/final_test_seed20261130.json`, `machine-learning/diabetes/results/pima/final_test_seed20261130.json`
