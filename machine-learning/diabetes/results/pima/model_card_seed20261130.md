# Model card: pima — logreg

**Status:** research prototype. Not a medical device; not for diagnosis or any decision about a person.

> **Caveat:** Test rows were inspected in Experiment 0 (decision #20); not confirmatory evidence.

## 1. Model details

- **Model:** `logreg` (transparent linear baseline), scikit-learn 1.9.1. Hyperparameters: `{"C": 10.0, "class_weight": "balanced"}`.
- **Pipeline:** zeros in Glucose, BloodPressure, SkinThickness, Insulin, BMI treated as missing → median imputation → standardisation → model; all fitted on development rows only.
- **Output:** probability of class 1 (a model score, not a validated risk).
- **Selection:** highest mean cross-validated PR-AUC on development rows (CV record `pima-20261130T174204Z`).
- **Fitted by:** D5 run `pima-final-20261202T214827Z`, code `8cef615f27`, seed 20261130.

| Model | CV PR-AUC (mean ± SD) |
|---|---|
| logreg **(selected)** | 0.732 ± 0.068 |
| tree | 0.665 ± 0.049 |
| random_forest | 0.709 ± 0.060 |
| hist_gb | 0.695 ± 0.048 |
| svm | 0.723 ± 0.069 |
| mlp | 0.678 ± 0.091 |

## 2. Intended use

- Research prototype for an undergraduate dissertation: comparing model families on a public dataset under a pre-declared protocol, and demonstrating a non-diagnostic web interface.
- Intended users: the dissertation author, supervisor and examiners.

**Out of scope:**

- Diagnosis, screening, triage or any decision about a real person.
- Use as a calibrated or validated individual risk estimate.
- Use on populations, measurement methods or questionnaires other than the source dataset's.
- Comparison of scores across the three diabetes datasets: they are different tasks with different targets.

## 3. Data

- **Source file:** `pima/pima-indians-diabetes.csv` (sha256 `c1e0f7d59d2e…`). Source, licence and collection: `docs/claude/DATASET_REGISTRY.md`.
- **Target:** `Outcome`, positive = 1. Experiment 0 test rows were previously inspected; Pima results are development evidence.
- **Development rows (training and selection):** 614, positive share 0.349.
- **Test rows (held out, evaluated once):** 154, positive share 0.351.
- **Split:** stratified, seed 20261130, identical feature rows kept on one side; frozen in `split_seed20261130.json`.

## 4. Test performance (D5, one time)

95% percentile bootstrap intervals (2000 resamples, cluster resampling).

| Model | PR-AUC | ROC-AUC | Brier | ECE |
|---|---|---|---|---|
| logreg | 0.672 [0.541, 0.802] | 0.808 [0.735, 0.873] | 0.182 [0.147, 0.218] | 0.128 |

**Decision thresholds for `logreg`** (chosen on development out-of-fold scores, then fixed):

| Policy | Threshold | Recall | Specificity | Precision | Balanced acc. |
|---|---|---|---|---|---|
| default | predict() | 0.704 [0.571, 0.820] | 0.740 [0.647, 0.821] | 0.594 [0.470, 0.709] | 0.722 [0.642, 0.795] |
| max_f1 | 0.492 | 0.704 [0.571, 0.820] | 0.720 [0.628, 0.806] | 0.576 [0.449, 0.694] | 0.712 [0.632, 0.784] |
| recall_0.80 | 0.446 | 0.741 [0.617, 0.857] | 0.660 [0.570, 0.753] | 0.541 [0.425, 0.652] | 0.700 [0.620, 0.775] |

> ⚠ The `recall_0.80` threshold reached recall 0.74 on test: the development threshold did not transfer to this test set.

## 5. What the model relies on (explanations, development rows)

Interventional Shapley values on the margin scale, 614 development rows (record `shap_dev_seed20261130.json`). Stability across a second seed: rank correlation 0.98. These describe the model, not causes.

| Rank | Feature | Mean \|SHAP\| [95% CI] | Direction ρ |
|---|---|---|---|
| 1 | Glucose | 1.006 [0.946, 1.068] | +0.99 |
| 2 | BMI | 0.539 [0.505, 0.574] | +0.98 |
| 3 | Pregnancies | 0.383 [0.360, 0.406] | +0.99 |
| 4 | DiabetesPedigreeFunction | 0.271 [0.254, 0.290] | +1.00 |
| 5 | BloodPressure | 0.123 [0.115, 0.132] | -0.92 |

Coding: Numeric measurements; 0 in Glucose, BloodPressure, SkinThickness, Insulin and BMI means not measured and is imputed inside the model.

## 6. Factors and subgroups

- Subgroup performance was **not evaluated** (not in the pre-declared D5 protocol). The test set is spent, so any subgroup analysis now would be exploratory and needs a recorded decision.
- Development-row positive shares by age and BMI band (sample description, not risk): `descriptive_dev_seed20261130.md`.

## 7. Caveats and recommendations

- Test rows were inspected in Experiment 0 (decision #20); not confirmatory evidence.
- The model learned associations in one public dataset; they are not causes.
- Test results come from one held-out split evaluated once (D5). The test set is now spent: any further analysis of these rows is exploratory.
- Performance in subgroups (age, sex, BMI) was not evaluated; the pre-declared protocol did not include it.
- Scores rank cases; thresholds trade recall against specificity and must not be read as a diagnosis.

## 8. Provenance

| Record | Id / file | Code |
|---|---|---|
| Frozen split | `split_seed20261130.json` | — |
| Cross-validation | `pima-20261130T174204Z` | `24da7673b8` |
| Final test (D5) | `pima-final-20261202T214827Z` | `8cef615f27` |
| Explanations | `shap_dev_seed20261130.json` | `bf0176689a` |
| Descriptive | `descriptive_dev_seed20261130.json` | `c60cfa191e` |
| This card | generated 2026-12-03T12:10:51+00:00 | `e6eed4a18d` |

Card structure: Mitchell, M. et al. (2019) 'Model Cards for Model Reporting', Proceedings of the Conference on Fairness, Accountability, and Transparency (FAT* '19), pp. 220-229. doi:10.1145/3287560.3287596.
