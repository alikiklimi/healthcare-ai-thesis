# T6. Dermatology: HAM10000 5-fold development cross-validation

Mean ± sample SD over the 5 validation folds of the frozen lesion-grouped split. Development evidence for model choice, not a final test result; these numbers do not use the ISIC 2018 test set (its one-time result for the final model is in T10). Means are slightly optimistic: fold 0 also chose the learning rates, and each validation fold chose its best epoch. Balanced accuracy was the predeclared selection metric. Research prototype; model scores, not clinical risk. Not for diagnosis.

| Model | LR | Max epochs / patience | Balanced acc. | Macro-F1 | Macro AUROC (OvR) | Accuracy | Best epoch per fold |
|---|---|---|---|---|---|---|---|
| ResNet-18 (fine-tuned) | 0.0003 | 15 / 3 | 0.766 ± 0.019 | 0.660 ± 0.042 | 0.958 ± 0.006 | 0.751 ± 0.055 | 11, 6, 14, 14, 10 |
| Small CNN (from scratch) | 0.0003 | 20 / 4 | 0.599 ± 0.009 | 0.459 ± 0.012 | 0.897 ± 0.008 | 0.624 ± 0.015 | 15, 20, 18, 18, 18 |
| ResNet-18 (frozen features) | 0.003 | 10 / 3 | 0.562 ± 0.024 | 0.395 ± 0.024 | 0.873 ± 0.010 | 0.576 ± 0.055 | 5, 6, 2, 9, 9 |

Sources: `machine-learning/dermatology/results/ham10000/cv_summary.json`
