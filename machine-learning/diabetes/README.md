# Diabetes research package

Research prototype only. Model scores are not calibrated clinical risk, and no result here is a diagnosis.

## Layout

| Path | Purpose |
|---|---|
| `training/train_pima.py` | **Experiment 0**: the historical Pima Logistic Regression PoC that feeds the API. See `docs/experiments/EXPERIMENT_000_PIMA_POC.md`. |
| `src/diabetes_ml/` | Benchmark harness for formal experiments; `bootstrap.py` holds the (cluster) bootstrap confidence intervals prepared for the final test evaluation |
| `results/<dataset>/` | Aggregate results (JSON + Markdown) and frozen split files. No raw data, no models. |
| `tests/` | Tests on synthetic data only (run in CI) |

## Setup

```bash
cd machine-learning/diabetes
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt     # exact pinned versions
pytest
```

Datasets go in the git-ignored `data/raw/` at the repository root, at the paths and SHA-256 checksums in `docs/claude/DATASET_REGISTRY.md`. The loaders refuse files whose checksum doesn't match.

## Running the benchmark

```bash
# from machine-learning/diabetes, with the venv active
PYTHONPATH=src python -m diabetes_ml.benchmark --dataset pima
PYTHONPATH=src python -m diabetes_ml.benchmark --dataset early_stage
PYTHONPATH=src python -m diabetes_ml.benchmark --dataset cdc_binary --n-jobs 8   # slow: hours
```

## Descriptive age/BMI statistics (W1, decision #32)

```bash
PYTHONPATH=src python -m diabetes_ml.descriptive --dataset all
```

Writes `results/<dataset>/descriptive_dev_seed20261130.{json,md}`.

- **Development rows only:** the frozen split is verified, and test rows are excluded.
- **What the numbers are:** unweighted sample proportions with 95% Wilson intervals. They are not population prevalence and not individual risk.
- **Anonymity:** bands with fewer than 10 rows are suppressed, and no minimum or maximum values are reported.
- **CDC coding:** age bands are BRFSS `_AGEG5YR`, and BMI bands follow `_BMI5CAT`. Both were verified in the CDC 2015 calculated-variables document.

## Model explanations (WP3, decision #39)

```bash
PYTHONPATH=src python -m diabetes_ml.explain --dataset all
```

Writes `results/<dataset>/shap_dev_seed20261130.{json,md}`. Run it from a clean commit; it refuses uncommitted code.

- **Models:** the D5 CV-selected model and logistic regression, rebuilt with the hyperparameters in the D5 record and refit on development rows.
- **Rows:** development rows only; the frozen split is verified and test rows are never explained.
- **Method:** interventional Shapley values by antithetic permutation sampling with the whole background set (100 rows). They are exact for additive models, and each row's values add up to its score. Implemented with numpy, so no `shap` dependency.
- **Scale:** the model's margin (log-odds or SVM decision value), not probability or risk.
- **Reported:** aggregates only (mean |SHAP| with a bootstrap interval, mean SHAP, direction, stability across seeds). Per-row values are not saved.
- **Limits:** these show what the model uses, not causes. With correlated features the credit can be shared or misplaced.

## Model cards (WP3)

```bash
PYTHONPATH=src python -m diabetes_ml.model_card --dataset all
```

Writes `results/<dataset>/model_card_seed20261130.md`, one card per dataset for the D5 CV-selected model, with logreg for comparison. The structure follows Mitchell et al. (2019), "Model Cards for Model Reporting".

- **Built from committed records only:** frozen split, CV, D5 final test, explanations and descriptive statistics. It never opens a dataset or scores a row, so a card cannot add a new result.
- **Consistency checks:** it refuses if a record is missing, if the D5 record doesn't match the frozen split, or if the explanations came from another D5 run.
- **Warnings:** it flags a `recall_0.80` threshold that missed its target on test by more than 0.05.

## App exports (WP4, decision #40)

```bash
# D5 Pima logreg parameters for the API and the static demo (git-ignored outputs only)
PYTHONPATH=src python -m diabetes_ml.export_app params \
  --out ../../backend/models/pima_d5_logreg.json --out ../../frontend/public/models/pima-d5-lr.json
# Aggregate results for the app's results section (committed)
PYTHONPATH=src python -m diabetes_ml.export_app summary
```

- **`params`:** refits the D5 Pima logistic regression on development rows, with the frozen split verified and the D5 hyperparameters. It checks that the exported formula reproduces scikit-learn exactly on those rows. The output is plain JSON, never pickle, and holds fitted parameters (weights), so it is git-ignored and never committed.
- **`summary`:** writes `frontend/src/results/diabetesResults.json` from committed records only: D5 metrics with intervals, thresholds and the top explanation features. A test fails if it drifts from the records.

## Final test evaluation (D5, one time only)

```bash
PYTHONPATH=src python -m diabetes_ml.final_eval --dataset all --n-jobs 3
```

The protocol is fixed in the docstring of `src/diabetes_ml/final_eval.py` and was committed before any test row was scored. In short:

- Hyperparameters, refit and thresholds come from development rows only.
- Every model is fitted before the test rows are touched.
- Each model is scored once, with 95% bootstrap intervals and predeclared paired comparisons against logistic regression.

It refuses to run if:

- the code is uncommitted;
- the data or the frozen split don't match;
- a `final_test_seed20261130.json` record already exists.

Anything evaluated on the test set after that record exists must be labelled exploratory.

## How an experiment is run

1. **Load and validate.** Check the checksum, columns, row count and allowed values, then apply fixed category mappings (Yes/No → 1/0). These mappings are lookups, not learned from data, so they can't leak.
2. **Freeze the final test set.** One stratified fold (~20%) is held out with seed `20261130` and written to `results/<dataset>/split_seed20261130.json`. Later runs verify that file instead of overwriting it. **Test rows are never passed to any model, except once by the final evaluation below (D5).**
3. **Group duplicates where needed.** Identical feature rows share a group, so copies never sit on both sides of a split. This is on for `early_stage`, where 269 of 520 rows are duplicates.
4. **Nested cross-validation on development rows.** The outer loop is repeated stratified group k-fold and estimates performance. The inner loop runs a grid search that picks hyperparameters using PR-AUC (*proposed* selection metric).
5. **Keep all learned preprocessing inside the pipeline.** That covers zero→missing (Pima), median imputation and scaling, so each is fitted on training folds only and reproduced exactly at inference.
6. **Select thresholds without leakage (D4).** In each outer fold, the code gets out-of-fold scores for that fold's *training* rows (same inner CV, selected hyperparameters), picks a threshold from them, and applies it once to the validation rows. There are two predeclared policies, and both are always reported:
   - `max_f1`: the threshold that maximises F1.
   - `recall_0.80`: the highest threshold that catches at least 80% of positives on the training rows. This *raises or lowers* recall toward 0.80, trading specificity. The 0.80 target is illustrative, not clinical.
7. **Check calibration (D4).** For models with probabilities, report the expected calibration error (10 equal-width bins) and pooled reliability bins. Models are not recalibrated yet.
8. **Report.** Accuracy, balanced accuracy, precision, recall, specificity, F1, ROC-AUC, PR-AUC and Brier score, as mean ± SD over outer folds, plus pooled confusion matrices and the best parameters per fold. Each report also records the code commit, library versions, dataset checksum and split fingerprints.

The matrix: `dummy`, `logreg`, `tree`, `random_forest`, `hist_gb`, `svm`, `mlp` × `pima`, `early_stage`, `cdc_binary`. Datasets are separate tasks; never compare their scores as equivalent.

## Not done yet

- Subgroup performance (not in the D5 protocol; would be exploratory and needs a recorded decision).
- CDC target choice is pending (D1). `cdc_binary` uses the Kaggle binary file, in which prediabetes is negative.
- The MLP is scikit-learn's `MLPClassifier`; a Keras variant is optional and needs a recorded decision.
