# Reproducing the results

How to reproduce every committed result from scratch: environment, data, commands, and what each command writes. Two generated reports sit next to this file:

- `AUDIT.md` checks that each committed record is traceable to its code, data and split (`python -m thesis_report.audit`; CI keeps it up to date).
- `RERUN.md` lists the re-execution checks: the experiments were run again and compared field by field with the committed records (`python -m thesis_report.rerun`).

Dermatology (HAM10000 / ISIC 2018) is covered in part: the 5-fold cross-validation (~25 h on CPU) is not repeated; see section 4.

## 1. Environment

- Python 3.14 was used for the recorded runs; CI tests on 3.12. The exact library versions are stored in each record under `environment` (e.g. scikit-learn 1.9.1, numpy 2.5.5, pandas 3.1.1).
- One virtual environment per package, from the package folder:

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt        # machine-learning/diabetes, machine-learning/covid, machine-learning/dermatology
pip install -r requirements-train.txt      # machine-learning/dermatology only: PyTorch (CPU builds)
```

- Every command below runs from the package folder with `PYTHONPATH=src`.
- Results are only accepted from a clean commit: the record stores the commit and `dirty: false`, and the D5, SHAP and re-run commands refuse to run on a dirty tree.

## 2. Data

Raw data are never committed. Place each file under `data/raw/` at the repository root, at the path shown, and check its SHA-256. The loaders refuse a file whose checksum differs from the expected value pinned in the code (the same value as in the registry).

| Dataset | Local path (under `data/raw/`) | SHA-256 of the file | Source (see `docs/claude/DATASET_REGISTRY.md`) |
|---|---|---|---|
| Pima Indians Diabetes | `pima/pima-indians-diabetes.csv` | `c1e0f7d59d2e366cff1ab9fee1796e1e381ea5da64c6d96ef4baabf1eda5f238` | Kaggle re-upload (kumargh) |
| Early Stage Diabetes Risk Prediction | `early_stage/diabetes_data_upload.csv` | `7889d9d0beb7dd1ccc58da99f72763f16afb259b5dbbaa086f8195366ff66137` | UCI ML Repository, dataset 529 |
| CDC BRFSS 2015 health indicators (binary) | `cdc/diabetes_binary_health_indicators_BRFSS2015.csv` | `19f367e3e3350768f0c144c5d73ee5b355f67a57eaaa86ca7bd8aec594d8b1d0` | Kaggle (alexteboul), derived from CDC BRFSS 2015 |
| HAM10000 metadata (development set) | `ham10000/HAM10000_metadata.csv` (+ images in `ham10000/images/`) | `de17ec44cb25ea9c3f6378ba18d69224c740afd62e86ec2edc6a894d6aa663d3` | Harvard Dataverse, HAM10000 (CC BY-NC 4.0) |
| ISIC 2018 Task 3 test labels (external test) | `ham10000/ISIC2018_Task3_Test_GroundTruth.csv` (+ images in `ham10000/isic2018_test_images/`) | `40ec93c1a1264586cd1a3b636b2fbc2c46c7c4c17eb5c05115939c045ffa7896` | ISIC 2018 challenge, Task 3 |
| WHO COVID-19 weekly data | `who_covid/WHO-COVID-19-global-data.csv` | `fcea1e8b168c99b69aa611ca46e486c51f04a88e27e92c1d7b07f033ab9951ce` | WHO COVID-19 dashboard, "More resources" |

```bash
cd data/raw && sha256sum -c SHA256SUMS      # local checksum list
```

The registry still marks the source *version* of the three diabetes files as `TO_VERIFY`. The SHA-256 is what identifies them. WHO revises past weeks, so a newer download will have a different checksum and different results.

## 3. Commands, in order

### Diabetes (`machine-learning/diabetes`)

| Step | Command | Writes (under `results/<dataset>/`) |
|---|---|---|
| Development CV, freezes the split | `python -m diabetes_ml.benchmark --dataset pima` (then `early_stage`, then `cdc_binary --n-jobs 8`; CDC is slow) | `split_seed20261130.json`, `<dataset>-<UTC>.json/.md` |
| Descriptive statistics (W1) | `python -m diabetes_ml.descriptive --dataset all` | `descriptive_dev_seed20261130.json/.md` |
| D5 one-time final test | `python -m diabetes_ml.final_eval --dataset all --n-jobs 3` | `final_test_seed20261130.json/.md`, `final_test_scores_seed20261130.csv.gz` |
| Explanations (dev rows) | `python -m diabetes_ml.explain --dataset all` | `shap_dev_seed20261130.json/.md` |
| Model cards | `python -m diabetes_ml.model_card --dataset all` | `model_card_seed20261130.md` |
| App summary | `python -m diabetes_ml.export_app summary` | `frontend/src/results/diabetesResults.json` |
| App model parameters (never commit) | `python -m diabetes_ml.export_app params --out ../../backend/models/pima_d5_logreg.json --out ../../frontend/public/models/pima-d5-lr.json` | git-ignored JSON |

D5 uses the pinned CV records listed in `final_eval.CV_RECORDS`. A fresh benchmark run gets a new run id, so to repeat D5 on a new CV record, pass it explicitly (this is what `thesis_report.rerun` does).

### COVID (`machine-learning/covid`)

| Step | Command | Writes |
|---|---|---|
| W2/W3 forecasting | `python -m covid_ml.run` | `results/who_weekly/who_weekly_report.json/.md`, `forecasts.csv.gz` |
| App analytics | `python -m covid_ml.export_app` | `frontend/src/results/analytics.json` |

### Dermatology (`machine-learning/dermatology`)

| Step | Command | Writes (under `results/ham10000/`) |
|---|---|---|
| Frozen split | `python -m derm_ml.splits` | `split_*.json` |
| 5-fold CV (~25 h CPU) | `python -m derm_ml.train --model resnet18 --fold <k> --lr 3e-4 --epochs 12` for each fold and setting | `runs/<run id>.json` (weights git-ignored) |
| CV summary | `python -m derm_ml.cv_summary` | `cv_summary.json/.md` |
| Final refit (decision #41, ~1.5 h) | `python -m derm_ml.train --model resnet18 --fold all --lr 3e-4 --epochs 11` | `runs/resnet18-foldall-…json` |
| ISIC 2018 one-time test | `python -m derm_ml.holdout --refit results/ham10000/runs/<refit>.json` | `holdout_isic2018.json/.md`, `holdout_isic2018_scores.csv.gz` |
| Grad-CAM (local only) | `python -m derm_ml.gradcam --refit …` | `runs/gradcam/` (git-ignored; CC BY-NC images) |
| Model card | `python -m derm_ml.model_card` | `model_card_resnet18.md` |
| ONNX for the backend | `python -m derm_ml.export_onnx --refit …` | `onnx_export.json`; the ONNX file is git-ignored |

Each training record stores the commit and a dirty flag; the test evaluation and the export refuse a refit that was not trained on a clean commit, and refuse to run on a dirty tree.

### Checks (`machine-learning/reporting`)

```bash
PYTHONPATH=src python -m thesis_report.audit                       # rewrites docs/reproducibility/AUDIT.md
PYTHONPATH=src python -m thesis_report.rerun --data-root ../../data/raw --work /tmp/rerun   # Pima, Early Stage, COVID
PYTHONPATH=src python -m thesis_report.rerun --data-root ../../data/raw --work /tmp/rerun --datasets cdc_binary --no-covid
# dermatology: run with the dermatology environment's Python (PyTorch), detached, ~1.5 h
PYTHONPATH=src ../dermatology/.venv/bin/python -m thesis_report.rerun --data-root ../../data/raw --work /tmp/rerun --datasets --no-covid --dermatology
```

The re-run writes only to `--work`, never to `results/`. It records the outcome in `docs/reproducibility/rerun-<UTC>.json` and `RERUN.md`.

## 4. What "reproduced" means here

The re-run repeats each frozen procedure with the same seeds and data, then compares the new record with the committed one. Every number must be exactly equal. Only fields that identify a run are ignored: run ids, timestamps, the code commit, the environment block and durations. The D5 re-run recomputes test scores that were reported once already. It is a reproduction check only: nothing is selected or changed because of it.

When a check differs only in numbers, `RERUN.md` also shows the largest relative difference, |a − b| / max(|a|, |b|), so a rounding-level difference can be told apart from a real one. This is context only: the verdict stays exact, and any difference is still reported as **differs**. A missing field, a changed list length or changed text has no magnitude.

### Known differences: CDC re-run of 2026-12-05

The CDC re-run reproduced the frozen split, the descriptive statistics and SHAP exactly. **The D5 test-score file is byte-identical** (every predicted score on every test row), and every metric in the development CV and the D5 record is identical. 14 fields differ, all of them decision thresholds of the logistic regression:

- development CV: 12 fields (per-fold thresholds within 1.5e-15 relative; the across-fold SD of the thresholds within 9.7e-14);
- D5: 2 fields (the same recall-0.80 threshold, stored twice; 4.4e-16 relative).

These are differences in the last one or two digits of a double-precision number. The probable cause is the order in which parallel numerical routines add numbers, which can vary between runs. The Python and library versions were identical; only the Linux kernel patch level differed. No reported number changes. The results report these thresholds to three or four decimals (for example 0.1261), and those are unchanged, as are the confusion matrices.

### Dermatology: what the re-run covers

- **Repeated:** the frozen split (exact), the CV summary recomputed from the committed fold records (exact), the final refit with the committed settings, and the ISIC 2018 evaluation of that new refit (record and per-image scores).
- **Not repeated:** the 5-fold cross-validation itself (~25 h on CPU). The fold records are committed and the summary is recomputed from them, but the folds were not retrained.
- **Not compared:** Grad-CAM overlays (local images only) and the ONNX export, which is checked separately for parity with PyTorch.
- **Result of 2026-12-07 (code `bb4e75f`):** all four checks identical. The refit weights have the same SHA-256 (`5cffce0e…`), and the ISIC 2018 record and per-image score file match exactly. Same machine, Python and library versions; CPU training in PyTorch is not guaranteed to be bit-for-bit repeatable on other hardware or versions. The committed test result stays the one reported; the re-run selects or changes nothing.

Experiment 0 (the original Pima proof of concept) is a historical run and is not part of this procedure.
