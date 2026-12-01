# Dermatology research package (in progress)

Research prototype only. No result here is a diagnosis.

Data: HAM10000 for development and the ISIC 2018 Task 3 test set as the one-time hold-out. Both live in the git-ignored `data/raw/ham10000/`; see `docs/claude/DATASET_REGISTRY.md` for sources, licence (CC BY-NC 4.0) and checksums. Images and weights are never committed.

| Path | Purpose |
|---|---|
| `scripts/audit_ham10000.py` | Safe extraction and integrity/label/exact-duplicate audit. Writes aggregates only |
| `scripts/near_duplicates.py` | Calibrated near-duplicate check (development set, and test vs. development) |

```bash
# from the repository root; Pillow and NumPy versions in requirements.txt
python -I machine-learning/dermatology/scripts/audit_ham10000.py data/raw/_downloads/ham10000 data/raw/ham10000 /tmp/ham_audit.json
python -I machine-learning/dermatology/scripts/near_duplicates.py data/raw/ham10000 /tmp/ham_neardup.json
```

Results: `docs/claude/DERMATOLOGY_DATA_AUDIT.md`. Training code (PyTorch + torchvision, decisions #25, #26) is not written yet.
