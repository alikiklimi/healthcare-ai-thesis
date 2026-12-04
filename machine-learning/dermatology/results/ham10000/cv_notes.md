# HAM10000 5-fold CV: limitations and run history

Companion to the generated `cv_summary.md`. Development-CV evidence only; not a final test result and not a diagnosis.

## Limitations

- **Optimistic means.** Fold 0 chose the learning rates and is also one of the five CV folds. In every fold, the validation fold also picks the best epoch (early stopping). Both make the CV means slightly optimistic. The ISIC 2018 hold-out is unaffected.
- **Small CNN was still improving at its cap.** Its best epoch was 18–20 of 20 in folds 1–4, so its scores reflect a fixed CPU budget (20 epochs), not its ceiling.
- **ResNet-18 (fine-tuned)** reached its best epoch at 14 of 15 in folds 2 and 3; the other folds stopped early.
- **Few settings.** Only two learning rates per model were tried (fold-0 grid).
- **Spread.** The SD is over five folds of one split; it describes fold-to-fold variation, not uncertainty about performance on new data.

## Run history (from the local `runs/cv.log`)

- All CV runs used commit `74357a6` (clean). Fold 0 of `small_cnn` and `resnet18_frozen` is reused from the fold-0 grid (commit `52fa08a`, clean). The package code (`src/`, `scripts/`) is identical between the two commits, and the settings are the same. `resnet18` fold 0 was rerun because the grid capped it at 12 epochs and the CV uses 15.
- 2026-12-02 21:03:33 UTC: the first launch failed at import on every run (`PYTHONPATH` was not set in the launcher); nothing trained and no record was written. Fixed and relaunched at 21:03:47 UTC.
- 2026-12-02 22:24 UTC: an orderly system reboot (not a code error) stopped `resnet18_frozen` fold 4 at epoch 2. That run was lost with no record, and it was rerun from scratch at 22:27 UTC. The remaining runs then completed in order.
- 2026-12-03 21:42:47 UTC: all CV runs done.
- Each committed record comes from a single uninterrupted run. `scripts/run_cv.sh` is the full launcher sequence; the resume after the reboot ran the same commands for the runs not yet done.

## What this supports (proposal, not a decision)

- The fine-tuned ResNet-18 has the highest mean validation balanced accuracy (the predeclared selection metric) and is the highest in every fold, so under decision #29 it is the candidate for the refit on all development images and the single ISIC 2018 evaluation (WP7).
- The refit needs a fixed epoch count, because there is no validation fold to stop on. Its best epochs per fold were 11, 6, 14, 14 and 10 (mean 11). This is for Alice to decide before WP7.
