# Model card: early_stage — svm

**Status:** research prototype. Not a medical device; not for diagnosis or any decision about a person.

## 1. Model details

- **Model:** `svm` (margin classifier (RBF)), scikit-learn 1.9.1. Hyperparameters: `{"C": 10.0, "class_weight": null}`.
- **Pipeline:** median imputation → standardisation → model; all fitted on development rows only.
- **Output:** decision value (a model score, not a validated risk).
- **Selection:** highest mean cross-validated PR-AUC on development rows (CV record `early_stage-20261130T174324Z`).
- **Fitted by:** D5 run `early_stage-final-20261202T214855Z`, code `8cef615f27`, seed 20261130.

| Model | CV PR-AUC (mean ± SD) |
|---|---|
| logreg | 0.977 ± 0.016 |
| tree | 0.915 ± 0.068 |
| random_forest | 0.986 ± 0.015 |
| hist_gb | 0.983 ± 0.018 |
| svm **(selected)** | 0.990 ± 0.010 |
| mlp | 0.926 ± 0.071 |

## 2. Intended use

- Research prototype for an undergraduate dissertation: comparing model families on a public dataset under a pre-declared protocol, and demonstrating a non-diagnostic web interface.
- Intended users: the dissertation author, supervisor and examiners.

**Out of scope:**

- Diagnosis, screening, triage or any decision about a real person.
- Use as a calibrated or validated individual risk estimate.
- Use on populations, measurement methods or questionnaires other than the source dataset's.
- Comparison of scores across the three diabetes datasets: they are different tasks with different targets.

## 3. Data

- **Source file:** `early_stage/diabetes_data_upload.csv` (sha256 `7889d9d0beb7…`). Source, licence and collection: `docs/claude/DATASET_REGISTRY.md`.
- **Target:** `class`, positive = 1. Heavy duplication: only 251 unique rows. Group-aware splits are required.
- **Development rows (training and selection):** 416, positive share 0.615.
- **Test rows (held out, evaluated once):** 104, positive share 0.615.
- **Split:** stratified, seed 20261130, identical feature rows kept on one side; frozen in `split_seed20261130.json`.

## 4. Test performance (D5, one time)

95% percentile bootstrap intervals (2000 resamples, cluster resampling).

| Model | PR-AUC | ROC-AUC | Brier | ECE |
|---|---|---|---|---|
| svm | 0.981 [0.941, 1.000] | 0.966 [0.866, 1.000] | n/a | n/a (not a probability) |
| logreg | 0.973 [0.924, 0.999] | 0.957 [0.853, 0.998] | 0.091 [0.044, 0.148] | 0.116 |

Paired difference `svm` − `logreg` on the same resamples: PR-AUC +0.007 [-0.015, +0.037]; ROC-AUC +0.009 [-0.043, +0.066]. An interval containing 0 means not distinguished by this test set.

**Decision thresholds for `svm`** (chosen on development out-of-fold scores, then fixed):

| Policy | Threshold | Recall | Specificity | Precision | Balanced acc. |
|---|---|---|---|---|---|
| default | predict() | 0.844 [0.667, 0.977] | 0.975 [0.870, 1.000] | 0.982 [0.936, 1.000] | 0.909 [0.807, 0.982] |
| max_f1 | 0.236 | 0.797 [0.609, 0.946] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.898 [0.805, 0.973] |
| recall_0.80 | 0.700 | 0.688 [0.491, 0.857] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.844 [0.745, 0.929] |

> ⚠ The `recall_0.80` threshold reached recall 0.69 on test: the development threshold did not transfer to this test set.

## 5. What the model relies on (explanations, development rows)

Interventional Shapley values on the margin scale, 416 development rows (record `shap_dev_seed20261130.json`). Stability across a second seed: rank correlation 0.93. These describe the model, not causes.

| Rank | Feature | Mean \|SHAP\| [95% CI] | Direction ρ |
|---|---|---|---|
| 1 | Polyuria | 0.432 [0.422, 0.444] | +0.87 |
| 2 | Gender | 0.229 [0.220, 0.238] | -0.84 |
| 3 | Polydipsia | 0.213 [0.208, 0.218] | +0.86 |
| 4 | Itching | 0.195 [0.187, 0.203] | -0.86 |
| 5 | visual blurring | 0.113 [0.106, 0.121] | +0.83 |

## 6. Factors and subgroups

- Subgroup performance was **not evaluated** (not in the pre-declared D5 protocol). The test set is spent, so any subgroup analysis now would be exploratory and needs a recorded decision.
- Development-row positive shares by age and BMI band (sample description, not risk): `descriptive_dev_seed20261130.md`.

## 7. Caveats and recommendations

- The model learned associations in one public dataset; they are not causes.
- Test results come from one held-out split evaluated once (D5). The test set is now spent: any further analysis of these rows is exploratory.
- Performance in subgroups (age, sex, BMI) was not evaluated; the pre-declared protocol did not include it.
- Scores rank cases; thresholds trade recall against specificity and must not be read as a diagnosis.

## 8. Provenance

| Record | Id / file | Code |
|---|---|---|
| Frozen split | `split_seed20261130.json` | — |
| Cross-validation | `early_stage-20261130T174324Z` | `24da7673b8` |
| Final test (D5) | `early_stage-final-20261202T214855Z` | `8cef615f27` |
| Explanations | `shap_dev_seed20261130.json` | `bf0176689a` |
| Descriptive | `descriptive_dev_seed20261130.json` | `c60cfa191e` |
| This card | generated 2026-12-03T12:10:51+00:00 | `e6eed4a18d` |

Card structure: Mitchell, M. et al. (2019) 'Model Cards for Model Reporting', Proceedings of the Conference on Fairness, Accountability, and Transparency (FAT* '19), pp. 220-229. doi:10.1145/3287560.3287596.
