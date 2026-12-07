# T10. Dermatology: one-time ISIC 2018 test result of the final model

The final model (decision #41: ResNet-18 fine-tuned, learning rate 0.0003, 11 epochs) was refit on all 10,015 development images and scored once on the ISIC 2018 Task 3 test images; nothing was selected or tuned on them. ISIC_0035068 has a label but no image in the official archive and is excluded. 95% percentile bootstrap intervals (2,000 resamples of lesions). CV balanced accuracy (mean ± SD over 5 folds, T6) is the development estimate. Same-source external test set (same clinics plus one external source), not independent external validation. Research prototype; model scores, not clinical risk. Not for diagnosis.

| Model | CV balanced acc. | Test balanced acc. [95% CI] | Macro-F1 [95% CI] | Macro AUROC (OvR) [95% CI] | Accuracy [95% CI] | Test images / lesions |
|---|---|---|---|---|---|---|
| ResNet-18 (fine-tuned) | 0.766 ± 0.019 | 0.774 [0.735, 0.810] | 0.708 [0.667, 0.742] | 0.960 [0.952, 0.967] | 0.758 [0.733, 0.782] | 1,511 / 1,222 |

Sources: `machine-learning/dermatology/results/ham10000/holdout_isic2018.json`, `machine-learning/dermatology/results/ham10000/cv_summary.json`
