# Model card: cdc_binary — hist_gb

**Status:** research prototype. Not a medical device; not for diagnosis or any decision about a person.

## 1. Model details

- **Model:** `hist_gb` (boosted tabular baseline), scikit-learn 1.9.1. Hyperparameters: `{"class_weight": null, "learning_rate": 0.05, "max_leaf_nodes": 31}`.
- **Pipeline:** median imputation → standardisation → model; all fitted on development rows only.
- **Output:** probability of class 1 (a model score, not a validated risk).
- **Selection:** highest mean cross-validated PR-AUC on development rows (CV record `cdc_binary-20261130T174522Z`).
- **Fitted by:** D5 run `cdc_binary-final-20261202T215029Z`, code `8cef615f27`, seed 20261130.

| Model | CV PR-AUC (mean ± SD) |
|---|---|
| logreg | 0.404 ± 0.004 |
| tree | 0.402 ± 0.004 |
| random_forest | 0.429 ± 0.004 |
| hist_gb **(selected)** | 0.432 ± 0.004 |
| svm | 0.404 ± 0.004 |
| mlp | 0.427 ± 0.003 |

## 2. Intended use

- Research prototype for an undergraduate dissertation: comparing model families on a public dataset under a pre-declared protocol, and demonstrating a non-diagnostic web interface.
- Intended users: the dissertation author, supervisor and examiners.

**Out of scope:**

- Diagnosis, screening, triage or any decision about a real person.
- Use as a calibrated or validated individual risk estimate.
- Use on populations, measurement methods or questionnaires other than the source dataset's.
- Comparison of scores across the three diabetes datasets: they are different tasks with different targets.

## 3. Data

- **Source file:** `cdc/diabetes_binary_health_indicators_BRFSS2015.csv` (sha256 `19f367e3e335…`). Source, licence and collection: `docs/claude/DATASET_REGISTRY.md`.
- **Target:** `Diabetes_binary`, positive = 1. Positive = diabetes; prediabetes is coded NEGATIVE in this file. Target choice pending (D1).
- **Development rows (training and selection):** 202,944, positive share 0.139.
- **Test rows (held out, evaluated once):** 50,736, positive share 0.139.
- **Split:** stratified, seed 20261130; frozen in `split_seed20261130.json`.

## 4. Test performance (D5, one time)

95% percentile bootstrap intervals (2000 resamples, row resampling).

| Model | PR-AUC | ROC-AUC | Brier | ECE |
|---|---|---|---|---|
| hist_gb | 0.433 [0.421, 0.445] | 0.829 [0.824, 0.834] | 0.097 [0.095, 0.099] | 0.003 |
| logreg | 0.406 [0.395, 0.418] | 0.822 [0.817, 0.827] | 0.099 [0.097, 0.101] | 0.012 |

Paired difference `hist_gb` − `logreg` on the same resamples: PR-AUC +0.027 [+0.021, +0.032]; ROC-AUC +0.008 [+0.006, +0.009]. An interval containing 0 means not distinguished by this test set.

**Decision thresholds for `hist_gb`** (chosen on development out-of-fold scores, then fixed):

| Policy | Threshold | Recall | Specificity | Precision | Balanced acc. |
|---|---|---|---|---|---|
| default | predict() | 0.160 [0.151, 0.169] | 0.982 [0.980, 0.983] | 0.584 [0.562, 0.605] | 0.571 [0.566, 0.575] |
| max_f1 | 0.239 | 0.603 [0.592, 0.614] | 0.844 [0.840, 0.847] | 0.385 [0.376, 0.394] | 0.723 [0.718, 0.729] |
| recall_0.80 | 0.134 | 0.802 [0.793, 0.811] | 0.698 [0.694, 0.703] | 0.301 [0.295, 0.308] | 0.750 [0.745, 0.755] |

## 5. What the model relies on (explanations, development rows)

Interventional Shapley values on the margin scale, 1,000 development rows (record `shap_dev_seed20261130.json`). Stability across a second seed: rank correlation 0.99. These describe the model, not causes.

| Rank | Feature | Mean \|SHAP\| [95% CI] | Direction ρ |
|---|---|---|---|
| 1 | GenHlth | 0.548 [0.529, 0.568] | +0.95 |
| 2 | Age | 0.392 [0.373, 0.411] | +0.95 |
| 3 | BMI | 0.392 [0.375, 0.408] | +0.99 |
| 4 | HighBP | 0.365 [0.361, 0.368] | +0.85 |
| 5 | HighChol | 0.280 [0.276, 0.284] | +0.86 |

Coding: Verified against the BRFSS 2015 codebook and UCI metadata (DATASET_REGISTRY.md): binary features 0 = no, 1 = yes; Sex 0 = female, 1 = male; GenHlth 1 = excellent ... 5 = poor (higher = worse self-rated health); MentHlth/PhysHlth = days not good in the past 30 (0-30); Education 1-6 and Income 1-8 (higher = more); Age = _AGEG5YR codes 1-13 (18-24 ... 80+).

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
| Cross-validation | `cdc_binary-20261130T174522Z` | `24da7673b8` |
| Final test (D5) | `cdc_binary-final-20261202T215029Z` | `8cef615f27` |
| Explanations | `shap_dev_seed20261130.json` | `008171f25b` |
| Descriptive | `descriptive_dev_seed20261130.json` | `c60cfa191e` |
| This card | generated 2026-12-03T12:33:17+00:00 | `d4ad7c1221` |

Card structure: Mitchell, M. et al. (2019) 'Model Cards for Model Reporting', Proceedings of the Conference on Fairness, Accountability, and Transparency (FAT* '19), pp. 220-229. doi:10.1145/3287560.3287596.
