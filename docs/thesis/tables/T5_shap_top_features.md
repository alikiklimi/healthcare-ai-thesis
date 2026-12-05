# T5. Diabetes: top 10 features by mean |Shapley value| (development rows)

Interventional Shapley values for the CV-selected model, on development rows only, on the model's margin (log-odds) scale. 95% bootstrap interval over explained rows. Rank stability = Spearman correlation of importances with a second sampling seed. These describe what the model uses, not causes of disease.

| Dataset | Model | Rank | Feature | Mean |SHAP| [95% CI] | Mean SHAP | Rank stability |
|---|---|---|---|---|---|---|
| CDC BRFSS 2015 | Hist. gradient boosting | 1 | GenHlth | 0.548 [0.529, 0.568] | +0.014 | 0.99 |
| CDC BRFSS 2015 | Hist. gradient boosting | 2 | Age | 0.392 [0.373, 0.411] | -0.086 | 0.99 |
| CDC BRFSS 2015 | Hist. gradient boosting | 3 | BMI | 0.392 [0.375, 0.408] | +0.060 | 0.99 |
| CDC BRFSS 2015 | Hist. gradient boosting | 4 | HighBP | 0.365 [0.361, 0.368] | -0.046 | 0.99 |
| CDC BRFSS 2015 | Hist. gradient boosting | 5 | HighChol | 0.280 [0.276, 0.284] | +0.003 | 0.99 |
| CDC BRFSS 2015 | Hist. gradient boosting | 6 | Sex | 0.125 [0.122, 0.129] | -0.002 | 0.99 |
| CDC BRFSS 2015 | Hist. gradient boosting | 7 | Income | 0.110 [0.105, 0.115] | +0.004 | 0.99 |
| CDC BRFSS 2015 | Hist. gradient boosting | 8 | HvyAlcoholConsump | 0.092 [0.086, 0.098] | +0.041 | 0.99 |
| CDC BRFSS 2015 | Hist. gradient boosting | 9 | CholCheck | 0.068 [0.058, 0.079] | +0.011 | 0.99 |
| CDC BRFSS 2015 | Hist. gradient boosting | 10 | HeartDiseaseorAttack | 0.061 [0.057, 0.065] | -0.018 | 0.99 |
| Early Stage | SVM (RBF) | 1 | Polyuria | 0.432 [0.422, 0.444] | -0.051 | 0.93 |
| Early Stage | SVM (RBF) | 2 | Gender | 0.229 [0.220, 0.238] | -0.008 | 0.93 |
| Early Stage | SVM (RBF) | 3 | Polydipsia | 0.213 [0.208, 0.218] | +0.002 | 0.93 |
| Early Stage | SVM (RBF) | 4 | Itching | 0.195 [0.187, 0.203] | -0.005 | 0.93 |
| Early Stage | SVM (RBF) | 5 | visual blurring | 0.113 [0.106, 0.121] | -0.008 | 0.93 |
| Early Stage | SVM (RBF) | 6 | Polyphagia | 0.097 [0.093, 0.100] | +0.004 | 0.93 |
| Early Stage | SVM (RBF) | 7 | weakness | 0.085 [0.080, 0.091] | -0.001 | 0.93 |
| Early Stage | SVM (RBF) | 8 | muscle stiffness | 0.085 [0.079, 0.091] | -0.011 | 0.93 |
| Early Stage | SVM (RBF) | 9 | Irritability | 0.084 [0.077, 0.089] | -0.018 | 0.93 |
| Early Stage | SVM (RBF) | 10 | delayed healing | 0.077 [0.071, 0.083] | -0.005 | 0.93 |
| Pima | Logistic regression | 1 | Glucose | 1.006 [0.946, 1.068] | +0.134 | 0.98 |
| Pima | Logistic regression | 2 | BMI | 0.539 [0.505, 0.574] | +0.112 | 0.98 |
| Pima | Logistic regression | 3 | Pregnancies | 0.383 [0.360, 0.406] | +0.072 | 0.98 |
| Pima | Logistic regression | 4 | DiabetesPedigreeFunction | 0.271 [0.254, 0.290] | -0.031 | 0.98 |
| Pima | Logistic regression | 5 | BloodPressure | 0.123 [0.115, 0.132] | -0.005 | 0.98 |
| Pima | Logistic regression | 6 | Age | 0.072 [0.067, 0.076] | +0.005 | 0.98 |
| Pima | Logistic regression | 7 | Insulin | 0.069 [0.060, 0.079] | -0.014 | 0.98 |
| Pima | Logistic regression | 8 | SkinThickness | 0.037 [0.034, 0.040] | +0.003 | 0.98 |

Sources: `machine-learning/diabetes/results/cdc_binary/shap_dev_seed20261130.json`, `machine-learning/diabetes/results/early_stage/shap_dev_seed20261130.json`, `machine-learning/diabetes/results/pima/shap_dev_seed20261130.json`
