# Model explanations (SHAP-style): pima

**Status:** EXPLANATIONS (WP3, decision #39), development rows only. They describe what the model uses, not causes or clinical risk. Research prototype.

**Caveat:** Test rows were inspected in Experiment 0 (decision #20); not confirmatory evidence.

- Data `pima/pima-indians-diabetes.csv` (sha256 `c1e0f7d59d2e…`), 614 development rows; test rows not used. D5 record `pima-final-20261202T214827Z`.
- Code `bf0176689a`
- Method: interventional Shapley values, antithetic permutation sampling, full background; 16 permutations per row, 100 background rows, seed 20261203. Per-row values are not saved.

**Limits:**

- Explains the model's score on the margin (log-odds) scale, not disease risk.
- Associations the model uses, not causes.
- Features are varied independently of each other (interventional values). With correlated features the credit can be split between them or given to unrealistic combinations.
- Computed on development rows, which the model was fitted on. They describe the model, not its test performance.
- Sampling estimate; stability across seeds is reported.

**Coding** (needed to read a direction):

- Numeric measurements; 0 in Glucose, BloodPressure, SkinThickness, Insulin and BMI means not measured and is imputed inside the model.

## logreg (CV-selected)

614 rows explained; base value (mean score on background) -0.538; additivity error ≤ 2.7e-15. Stability (second seed and background): importance rank correlation +0.98, same top 5: yes.

| Rank | Feature | Mean \|SHAP\| [95% CI] | Mean SHAP | Direction ρ (value vs SHAP) |
|---|---|---|---|---|
| 1 | Glucose | 1.006 [0.946, 1.068] | +0.134 | +0.99 |
| 2 | BMI | 0.539 [0.505, 0.574] | +0.112 | +0.98 |
| 3 | Pregnancies | 0.383 [0.360, 0.406] | +0.072 | +0.99 |
| 4 | DiabetesPedigreeFunction | 0.271 [0.254, 0.290] | -0.031 | +1.00 |
| 5 | BloodPressure | 0.123 [0.115, 0.132] | -0.005 | -0.92 |
| 6 | Age | 0.072 [0.067, 0.076] | +0.005 | +1.00 |
| 7 | Insulin | 0.069 [0.060, 0.079] | -0.014 | -0.33 |
| 8 | SkinThickness | 0.037 [0.034, 0.040] | +0.003 | +0.57 |

Direction ρ > 0: higher feature values push the score up for these rows; it is a summary of the model, not an effect estimate.
