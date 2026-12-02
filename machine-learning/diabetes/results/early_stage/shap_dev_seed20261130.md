# Model explanations (SHAP-style): early_stage

**Status:** EXPLANATIONS (WP3, decision #39), development rows only. They describe what the model uses, not causes or clinical risk. Research prototype.

- Data `early_stage/diabetes_data_upload.csv` (sha256 `7889d9d0beb7…`), 416 development rows; test rows not used. D5 record `early_stage-final-20261202T214855Z`.
- Code `bf0176689a`
- Method: interventional Shapley values, antithetic permutation sampling, full background; 16 permutations per row, 100 background rows, seed 20261203. Per-row values are not saved.

**Limits:**

- Explains the model's score on the margin (log-odds) scale, not disease risk.
- Associations the model uses, not causes.
- Features are varied independently of each other (interventional values). With correlated features the credit can be split between them or given to unrealistic combinations.
- Computed on development rows, which the model was fitted on. They describe the model, not its test performance.
- Sampling estimate; stability across seeds is reported.

**Coding** (needed to read a direction):

- Gender: Female = 0, Male = 1
- Polyuria, Polydipsia, sudden weight loss, weakness, Polyphagia, Genital thrush, visual blurring, Itching, Irritability, delayed healing, partial paresis, muscle stiffness, Alopecia, Obesity: No = 0, Yes = 1

## svm (CV-selected)

416 rows explained; base value (mean score on background) +0.493; additivity error ≤ 1.1e-15. Stability (second seed and background): importance rank correlation +0.93, same top 5: yes.

| Rank | Feature | Mean \|SHAP\| [95% CI] | Mean SHAP | Direction ρ (value vs SHAP) |
|---|---|---|---|---|
| 1 | Polyuria | 0.432 [0.422, 0.444] | -0.051 | +0.87 |
| 2 | Gender | 0.229 [0.220, 0.238] | -0.008 | -0.84 |
| 3 | Polydipsia | 0.213 [0.208, 0.218] | +0.002 | +0.86 |
| 4 | Itching | 0.195 [0.187, 0.203] | -0.005 | -0.86 |
| 5 | visual blurring | 0.113 [0.106, 0.121] | -0.008 | +0.83 |
| 6 | Polyphagia | 0.097 [0.093, 0.100] | +0.004 | +0.86 |
| 7 | weakness | 0.085 [0.080, 0.091] | -0.001 | +0.81 |
| 8 | muscle stiffness | 0.085 [0.079, 0.091] | -0.011 | -0.79 |
| 9 | Irritability | 0.084 [0.077, 0.089] | -0.018 | +0.67 |
| 10 | delayed healing | 0.077 [0.071, 0.083] | -0.005 | +0.27 |
| 11 | Genital thrush | 0.072 [0.067, 0.078] | -0.014 | +0.57 |
| 12 | Alopecia | 0.070 [0.065, 0.076] | -0.000 | -0.16 |
| 13 | sudden weight loss | 0.069 [0.065, 0.074] | -0.004 | +0.56 |
| 14 | partial paresis | 0.065 [0.060, 0.070] | +0.003 | +0.77 |
| 15 | Age | 0.059 [0.053, 0.065] | +0.001 | -0.35 |
| 16 | Obesity | 0.059 [0.052, 0.066] | -0.008 | +0.18 |

## logreg (baseline)

416 rows explained; base value (mean score on background) +1.649; additivity error ≤ 3.6e-15. Stability (second seed and background): importance rank correlation +1.00, same top 5: yes.

| Rank | Feature | Mean \|SHAP\| [95% CI] | Mean SHAP | Direction ρ (value vs SHAP) |
|---|---|---|---|---|
| 1 | Polyuria | 1.046 [1.032, 1.059] | -0.112 | +0.89 |
| 2 | Polydipsia | 1.022 [1.018, 1.025] | -0.023 | +0.89 |
| 3 | Gender | 0.837 [0.819, 0.858] | -0.000 | -0.85 |
| 4 | partial paresis | 0.573 [0.567, 0.579] | +0.017 | +0.87 |
| 5 | Irritability | 0.525 [0.500, 0.548] | -0.044 | +0.75 |
| 6 | Itching | 0.439 [0.437, 0.441] | -0.010 | -0.87 |
| 7 | Genital thrush | 0.364 [0.345, 0.383] | -0.019 | +0.75 |
| 8 | visual blurring | 0.300 [0.296, 0.303] | -0.052 | +0.87 |
| 9 | muscle stiffness | 0.216 [0.210, 0.222] | -0.016 | -0.85 |
| 10 | sudden weight loss | 0.208 [0.206, 0.209] | -0.018 | +0.86 |
| 11 | Age | 0.175 [0.164, 0.186] | +0.018 | -1.00 |
| 12 | Polyphagia | 0.155 [0.153, 0.158] | +0.014 | +0.87 |
| 13 | delayed healing | 0.141 [0.139, 0.142] | -0.012 | -0.87 |
| 14 | Alopecia | 0.089 [0.087, 0.092] | +0.002 | -0.84 |
| 15 | Obesity | 0.073 [0.067, 0.077] | -0.003 | +0.68 |
| 16 | weakness | 0.044 [0.043, 0.045] | +0.000 | +0.84 |

Direction ρ > 0: higher feature values push the score up for these rows; it is a summary of the model, not an effect estimate.
