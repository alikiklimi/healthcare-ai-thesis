# HAM10000 fold-0 setting selection (decision #29)

All runs: commit `52fa08a` (clean), frozen split `split_seed20261201.json`, train on folds 1–4 (8,012 images), validate on fold 0 (2,003 images). Selection metric: validation balanced accuracy (predeclared). The ISIC 2018 hold-out was not used. Weights are kept locally in the git-ignored `runs/` folder; per-image validation predictions and full histories are in `runs/*.json` next to this file.

These scores are for choosing settings only. They are single-fold validation scores, not results.

| Model | LR | Epochs run / max | Best epoch | Balanced acc. | Macro-F1 | Macro AUROC (OvR) | Min/epoch |
|---|---|---|---|---|---|---|---|
| resnet18 (fine-tuned) | 3e-4 | 12 / 12 | 11 | **0.780** | 0.682 | 0.962 | 6.5 |
| resnet18 (fine-tuned) | 1e-4 | 8 / 12 (early stop) | 5 | 0.764 | 0.685 | 0.958 | 6.3 |
| small_cnn | 3e-4 | 19 / 20 (early stop) | 15 | **0.606** | 0.447 | 0.885 | 10.7 |
| small_cnn | 1e-3 | 10 / 20 (early stop) | 6 | 0.485 | 0.351 | 0.834 | 11.0 |
| resnet18_frozen | 3e-3 | 8 / 10 (early stop) | 5 | **0.576** | 0.374 | 0.872 | 2.5 |
| resnet18_frozen | 1e-3 | 10 / 10 | 9 | 0.561 | 0.397 | 0.867 | 2.5 |

## Proposed 5-fold CV settings

| Model | LR | Max epochs | Patience | Reason |
|---|---|---|---|---|
| resnet18 | 3e-4 | 15 | 3 | Best epoch was 11 of 12, so it was still improving at the cap. |
| small_cnn | 3e-4 | 20 | 4 | Early-stopped at 19. |
| resnet18_frozen | 3e-3 | 10 | 3 | Early-stopped at 8. |

Worst-case compute from measured epoch times: about 8 h (resnet18), 18 h (small_cnn) and 2 h (resnet18_frozen).

## Limitations

- Fold 0 chose the learning rates and is also one of the 5 CV folds, so the CV mean is slightly optimistic. The ISIC 2018 hold-out is unaffected.
- Only two learning rates per model were tried.

## Interruptions (from the local run log)

- 2026-12-02 01:10 UTC: the PC froze during the first small_cnn lr=1e-3 run (after an S3 suspend/resume and I/O errors on an unrelated HDD; project data is on the NVMe SSD). That run was lost and no record was written.
- 09:14 UTC: both small_cnn runs restarted from scratch.
- 09:24 UTC: the restarted run was stopped by the assistant's tooling (not a code error) and restarted from scratch at 09:25.
- Each completed record comes from a single uninterrupted run. The four ResNet runs finished before the freeze.
