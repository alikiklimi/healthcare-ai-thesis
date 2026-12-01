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
``` Training code (PyTorch + torchvision, decisions #25, #26, budget #29) is not written yet. Training dependencies: `pip install -r requirements-train.txt` (CPU builds; not installed in CI).
