# Dermatology research package (in progress)

Research prototype only. No result here is a diagnosis.

Data: HAM10000 for development and the ISIC 2018 Task 3 test set as the one-time hold-out. Both live in the git-ignored `data/raw/ham10000/`; see `docs/claude/DATASET_REGISTRY.md` for sources, licence (CC BY-NC 4.0) and checksums. Images and weights are never committed.

| Path | Purpose |
|---|---|
| `scripts/audit_ham10000.py` | Safe extraction and integrity/label/exact-duplicate audit. Writes aggregates only |
| `scripts/near_duplicates.py` | Calibrated near-duplicate check (development set, and test vs. development) |
| `scripts/compute_probe.py` | Times image loading and training steps on this machine (random weights, no download, no metrics) → `results/compute_probe.json` |
| `src/derm_ml/data.py` | Loads and validates the HAM10000 metadata (checksum, columns, labels, no conflicting lesion labels) |
| `src/derm_ml/splits.py` | Frozen lesion-aware stratified 5-fold split (seed `20261201`), written once and verified on every run |
| `src/derm_ml/models.py` | `small_cnn` (from scratch), `resnet18` (ImageNet-pretrained, fine-tuned), `resnet18_frozen` (fixed features + linear head). Weights from torchvision's official URL, hash-checked, `weights_only` loading |
| `src/derm_ml/metrics.py` | Balanced accuracy (selection metric), macro-F1, per-class recall/precision, macro AUROC (one-vs-rest), confusion matrix |
| `src/derm_ml/train.py` | One model × one fold (or `--fold all` refit): class weights from the training fold, AdamW + cosine schedule, early stopping on validation balanced accuracy; record → `results/ham10000/runs/`, weights → git-ignored `runs/` |
| `scripts/run_fold0_selection.sh` | Fold-0 settings grid (decision #29); refuses to run on uncommitted code |
| `scripts/run_cv.sh` | 5-fold CV with the fold-0 settings (decision #29); refuses to run on uncommitted code |
| `src/derm_ml/cv_summary.py` | Reads the run records (JSON only) and writes `results/ham10000/cv_summary.{json,md}`: mean ± SD per model, per-fold scores, per-class recall |
| `results/ham10000/cv_summary.md`, `cv_notes.md` | 5-fold CV results (development evidence, not a final test) and their limitations and run history |
| `src/derm_ml/holdout.py` | One-time ISIC 2018 evaluation of the refit ResNet-18 (decision #41): checks the refit and its weights hash before reading any test label, write-once, lesion-bootstrap intervals → `results/ham10000/holdout_isic2018.{json,md}` + per-image scores |
| `src/derm_ml/gradcam.py` | Grad-CAM (last ResNet block) on the first 3 test images per class, after the hold-out evaluation; images to git-ignored `runs/gradcam/` |
| `src/derm_ml/model_card.py` | Model card of the final ResNet-18, generated from the hold-out record, the refit record and the CV summary (cross-checked: same run, weights hash, commit) → `results/ham10000/model_card_resnet18.md`; `--check` fails if it is stale |
| `results/ham10000/holdout_isic2018.{json,md}`, `holdout_isic2018_scores.csv.gz`, `model_card_resnet18.md` | The one-time ISIC 2018 result (balanced accuracy 0.774 [0.735, 0.810], 95% lesion bootstrap), per-image scores keyed by public image id, and the model card |
| `src/derm_ml/export_onnx.py` | ONNX export of the final model for the backend (WP8): checks the refit, exports to git-ignored `runs/<refit>/model.onnx`, checks parity on 64 development images against the backend's own preprocessing + onnxruntime, writes `results/ham10000/onnx_export.json` (the hash the backend pins) |
| `results/ham10000/split_seed20261201.{json,md}` | The frozen split: public image ids and fold numbers only |
| `tests/` | Synthetic-data tests (run in CI) |

```bash
# from the repository root; Pillow and NumPy versions in requirements.txt
python -I machine-learning/dermatology/scripts/audit_ham10000.py data/raw/_downloads/ham10000 data/raw/ham10000 /tmp/ham_audit.json
python -I machine-learning/dermatology/scripts/near_duplicates.py data/raw/ham10000 /tmp/ham_neardup.json
```

Results: `docs/claude/DERMATOLOGY_DATA_AUDIT.md`.

```bash
cd machine-learning/dermatology
pip install -r requirements-dev.txt && pytest
PYTHONPATH=src python -m derm_ml.splits      # writes the split once; later runs verify it
``` Training dependencies: `pip install -r requirements-train.txt` (CPU builds).

```bash
PYTHONPATH=src python -m derm_ml.train --model resnet18 --fold 0 --lr 3e-4 --epochs 12   # one run
nohup scripts/run_fold0_selection.sh > runs/fold0_selection.log 2>&1 &                    # fold-0 grid (~7 h CPU)
nohup scripts/run_cv.sh > runs/cv.log 2>&1 &                                              # 5-fold CV (~25 h CPU)
PYTHONPATH=src python -m derm_ml.cv_summary                                               # CV summary from the records
PYTHONPATH=src python -m derm_ml.train --model resnet18 --fold all --lr 3e-4 --epochs 11    # final refit (decision #41, ~1.5 h)
PYTHONPATH=src python -m derm_ml.holdout --refit results/ham10000/runs/<refit>.json          # ISIC 2018, once
PYTHONPATH=src python -m derm_ml.gradcam --refit results/ham10000/runs/<refit>.json          # after the hold-out
PYTHONPATH=src python -m derm_ml.model_card                                                # model card from the records (--check: is it current?)
PYTHONPATH=src python -m derm_ml.export_onnx --refit results/ham10000/runs/<refit>.json      # ONNX for the backend
```

Run records hold validation predictions keyed by public image id, plus provenance (commit, a dirty flag that also catches untracked package code, versions, metadata checksum, split fingerprint) and the SHA-256 of the saved weights (from decision #41 on). Fold scores are slightly optimistic because the validation fold also picks the best epoch. The final model is refit on all development images with a fixed epoch count, and the hold-out is scored once.
