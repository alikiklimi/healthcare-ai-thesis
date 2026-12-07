# T1. Datasets and frozen splits

Development/test sizes and test prevalence from the frozen splits recorded with each result. Datasets are analysed separately and never combined or compared as equivalent tasks.

| Dataset | Task | Role | Development | Test | Test prevalence | Grouped split |
|---|---|---|---|---|---|---|
| CDC BRFSS 2015 | binary diabetes label | primary evidence | 202,944 | 50,736 | 13.9% | no |
| Early Stage | binary diabetes label | secondary evidence | 416 | 104 | 61.5% | yes (duplicate groups kept together) |
| Pima | binary diabetes label | not confirmatory (test rows seen in Experiment 0) | 614 | 154 | 35.1% | yes (duplicate groups kept together) |
| HAM10000 | 7 dermoscopic classes | development CV; final model tested once on ISIC 2018 (T10) | 10,015 images | 1,511 images (ISIC 2018) | — | yes (by lesion; 7,469 lesions, 5 folds) |

Sources: `machine-learning/diabetes/results/cdc_binary/final_test_seed20261130.json`, `machine-learning/diabetes/results/early_stage/final_test_seed20261130.json`, `machine-learning/diabetes/results/pima/final_test_seed20261130.json`, `machine-learning/dermatology/results/ham10000/split_seed20261201.json`, `machine-learning/dermatology/results/ham10000/holdout_isic2018.json`
