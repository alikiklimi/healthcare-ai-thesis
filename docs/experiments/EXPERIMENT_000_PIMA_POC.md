# Experiment 0 — Pima Logistic Regression proof of concept

**Status:** historical, exploratory. Not a formal experiment under `docs/claude/ML_EXPERIMENTAL_PROTOCOL.md`.
**Purpose:** prove the end-to-end path (training → saved model → FastAPI → React demo). It was not designed to compare models or to support research conclusions.

> Research prototype only. These numbers are not clinical performance, and the model's scores are not calibrated risk estimates.

## Provenance

| Item | Value |
|---|---|
| Training code | `machine-learning/diabetes/training/train_pima.py` at commit `e2f368a` (immutable original). The current file is a refactor that produces a byte-identical model. |
| Original run | Alice's local PyCharm project `diabetesML`; model saved 2026-11-28 |
| Environment | Python 3.15.2 (macOS), scikit-learn 1.9.1, numpy 2.5.5, pandas 3.1.1, joblib 1.6.0 |
| Dataset | `pima` in `docs/claude/DATASET_REGISTRY.md`: headerless CSV, 768 rows, SHA-256 `c1e0f7d59d2e366cff1ab9fee1796e1e381ea5da64c6d96ef4baabf1eda5f238` (verified identical to the training copy) |
| Original artifact | `diabetes_model.joblib`, SHA-256 `69dcd9d65138094c5fbded29f69581c93a1955419f060952b4fd63821c94099d` (not committed) |

## Method

1. Read the 8 features and `Outcome` (1 = positive class).
2. Single stratified train/test split: 80/20, `random_state=42`, giving 614 train / 154 test rows.
3. Replace 0 with missing in `Glucose`, `BloodPressure`, `SkinThickness`, `Insulin`, `BMI`. This is done **outside** the saved pipeline, so the API repeats the step at inference.
4. Pipeline: median imputation + standardisation (the five columns above); standardisation (`Pregnancies`, `DiabetesPedigreeFunction`, `Age`); `LogisticRegression(max_iter=1000)` with default settings (lbfgs, L2, C=1).
5. Fit on train; evaluate once on test at the default 0.5 threshold.

## Historical results (test set, n = 154: 100 negative, 54 positive)

| Metric | Value |
|---|---|
| Accuracy | 0.7078 (109/154) |
| Confusion matrix `[[TN, FP], [FN, TP]]` | `[[82, 18], [27, 27]]` |
| Positive class precision / recall / F1 | 0.60 / 0.50 / 0.55 |
| Negative class precision / recall / F1 | 0.75 / 0.82 / 0.78 |

For context: always predicting "negative" would score 100/154 = 0.649 accuracy on this test set.

## Reproduction check (2026-11-30)

The committed script (with only the unused `import probability` removed) was re-run on the verified CSV with the same library versions, on Python 3.14.10 / Linux. It produced **identical** metrics and confusion matrix. The fitted model matched the original artifact numerically: coefficient difference ≤ 1.7e-16, predicted-probability difference ≤ 4.4e-16 on all 768 rows, and the same number of solver iterations. This is a **verification** of the historical run, not a new result. See `docs/claude/WORK_LOG.md`.

## Limitations

- **The test set has been inspected.** Any later Pima evaluation that reuses these rows is not an untouched confirmatory test.
- One split and no cross-validation, so there is no estimate of variability. With 154 test rows, one misclassification moves accuracy by 0.65 points.
- No baselines other than the implicit majority class, and no threshold tuning, calibration, ROC-AUC or PR-AUC.
- Zero-to-missing preprocessing lives outside the saved pipeline (a training/inference drift risk that the API mitigates by repeating the step).
- Recall for the positive class is 0.50: half of the positive cases in the test set were missed.
- Pima data cover a specific population (women of Pima heritage, aged 21+) and do not generalise to other populations.

## Not part of Experiment 0

The notebook `pima-indians-diabetes-database.ipynb` found in the original project ran in a Kaggle environment on a different (headered) CSV and reports cross-validation scores (0.773, 0.779, 0.75) for other models. It appears to be third-party material. **Its numbers are not Experiment 0 results and must not be reported as Alice's work without attribution.**
