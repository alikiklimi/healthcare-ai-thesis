# Model explanations (SHAP-style): cdc_binary

**Status:** EXPLANATIONS (WP3, decision #39), development rows only. They describe what the model uses, not causes or clinical risk. Research prototype.

- Data `cdc/diabetes_binary_health_indicators_BRFSS2015.csv` (sha256 `19f367e3e335…`), 202,944 development rows; test rows not used. D5 record `cdc_binary-final-20261202T215029Z`.
- Code `008171f25b`
- Method: interventional Shapley values, antithetic permutation sampling, full background; 16 permutations per row, 100 background rows, seed 20261203. Per-row values are not saved.

**Limits:**

- Explains the model's score on the margin (log-odds) scale, not disease risk.
- Associations the model uses, not causes.
- Features are varied independently of each other (interventional values). With correlated features the credit can be split between them or given to unrealistic combinations.
- Computed on development rows, which the model was fitted on. They describe the model, not its test performance.
- Sampling estimate; stability across seeds is reported.

**Coding** (needed to read a direction):

- Verified against the BRFSS 2015 codebook and UCI metadata (DATASET_REGISTRY.md): binary features 0 = no, 1 = yes; Sex 0 = female, 1 = male; GenHlth 1 = excellent ... 5 = poor (higher = worse self-rated health); MentHlth/PhysHlth = days not good in the past 30 (0-30); Education 1-6 and Income 1-8 (higher = more); Age = _AGEG5YR codes 1-13 (18-24 ... 80+).

## hist_gb (CV-selected)

1,000 rows explained; base value (mean score on background) -2.557; additivity error ≤ 3.6e-15. Stability (second seed and background): importance rank correlation +0.99, same top 5: yes.

| Rank | Feature | Mean \|SHAP\| [95% CI] | Mean SHAP | Direction ρ (value vs SHAP) |
|---|---|---|---|---|
| 1 | GenHlth | 0.548 [0.529, 0.568] | +0.014 | +0.95 |
| 2 | Age | 0.392 [0.373, 0.411] | -0.086 | +0.95 |
| 3 | BMI | 0.392 [0.375, 0.408] | +0.060 | +0.99 |
| 4 | HighBP | 0.365 [0.361, 0.368] | -0.046 | +0.85 |
| 5 | HighChol | 0.280 [0.276, 0.284] | +0.003 | +0.86 |
| 6 | Sex | 0.125 [0.122, 0.129] | -0.002 | +0.86 |
| 7 | Income | 0.110 [0.105, 0.115] | +0.004 | -0.96 |
| 8 | HvyAlcoholConsump | 0.092 [0.086, 0.098] | +0.041 | -0.41 |
| 9 | CholCheck | 0.068 [0.058, 0.079] | +0.011 | +0.29 |
| 10 | HeartDiseaseorAttack | 0.061 [0.057, 0.065] | -0.018 | +0.46 |
| 11 | MentHlth | 0.051 [0.049, 0.053] | -0.001 | -0.77 |
| 12 | Education | 0.048 [0.046, 0.050] | +0.005 | -0.85 |
| 13 | DiffWalk | 0.036 [0.033, 0.038] | +0.004 | +0.64 |
| 14 | PhysActivity | 0.017 [0.016, 0.017] | +0.002 | -0.74 |
| 15 | Stroke | 0.016 [0.013, 0.018] | +0.004 | +0.37 |
| 16 | Fruits | 0.014 [0.014, 0.015] | +0.000 | -0.72 |
| 17 | PhysHlth | 0.010 [0.010, 0.011] | -0.000 | +0.38 |
| 18 | Veggies | 0.008 [0.008, 0.009] | -0.001 | -0.63 |
| 19 | Smoker | 0.006 [0.006, 0.007] | +0.001 | -0.44 |
| 20 | AnyHealthcare | 0.002 [0.002, 0.003] | +0.000 | +0.20 |
| 21 | NoDocbcCost | 0.002 [0.002, 0.003] | -0.000 | +0.12 |

## logreg (baseline)

1,000 rows explained; base value (mean score on background) -2.384; additivity error ≤ 3.1e-15. Stability (second seed and background): importance rank correlation +0.99, same top 5: yes.

| Rank | Feature | Mean \|SHAP\| [95% CI] | Mean SHAP | Direction ρ (value vs SHAP) |
|---|---|---|---|---|
| 1 | GenHlth | 0.470 [0.450, 0.489] | +0.010 | +0.96 |
| 2 | HighBP | 0.376 [0.375, 0.376] | -0.051 | +0.86 |
| 3 | Age | 0.313 [0.298, 0.326] | -0.078 | +1.00 |
| 4 | BMI | 0.299 [0.279, 0.319] | +0.054 | +1.00 |
| 5 | HighChol | 0.285 [0.283, 0.287] | +0.001 | +0.87 |
| 6 | HvyAlcoholConsump | 0.132 [0.124, 0.140] | +0.054 | -0.41 |
| 7 | Sex | 0.130 [0.129, 0.131] | -0.004 | +0.86 |
| 8 | Income | 0.083 [0.079, 0.086] | -0.000 | -0.97 |
| 9 | CholCheck | 0.080 [0.069, 0.092] | +0.013 | +0.29 |
| 10 | PhysHlth | 0.046 [0.043, 0.049] | +0.002 | -0.87 |
| 11 | HeartDiseaseorAttack | 0.043 [0.040, 0.046] | -0.014 | +0.46 |
| 12 | Education | 0.032 [0.030, 0.033] | -0.001 | -0.94 |
| 13 | DiffWalk | 0.031 [0.029, 0.033] | +0.003 | +0.64 |
| 14 | Fruits | 0.020 [0.020, 0.020] | +0.001 | -0.83 |
| 15 | PhysActivity | 0.018 [0.017, 0.019] | +0.001 | -0.74 |
| 16 | MentHlth | 0.017 [0.016, 0.019] | -0.000 | -0.82 |
| 17 | Veggies | 0.010 [0.010, 0.011] | -0.001 | -0.67 |
| 18 | Stroke | 0.010 [0.008, 0.011] | +0.002 | +0.37 |
| 19 | AnyHealthcare | 0.008 [0.007, 0.009] | +0.001 | +0.35 |
| 20 | Smoker | 0.006 [0.006, 0.006] | +0.001 | -0.86 |
| 21 | NoDocbcCost | 0.004 [0.004, 0.004] | +0.000 | +0.51 |

Direction ρ > 0: higher feature values push the score up for these rows; it is a summary of the model, not an effect estimate.
