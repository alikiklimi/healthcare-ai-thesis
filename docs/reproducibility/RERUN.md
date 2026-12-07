# Re-execution checks (generated)

Each section is one run of `python -m thesis_report.rerun`; the JSON next to this file has the details.

## Re-run 2026-12-07 (code `bb4e75f5cb`)

Datasets: none; COVID: no; Dermatology: yes. Python 3.14.10. Numbers must match exactly; only run ids, timestamps, code commit and timings (fields ending in `seconds`) are ignored.

| Check | Committed record (code) | Result |
|---|---|---|
| dermatology: frozen split | `split_seed20261201.json` (``) | identical |
| dermatology: CV summary (committed fold records) | `cv_summary.json` (``) | identical |
| dermatology: final refit (incl. weights SHA-256) | `resnet18-foldall-lr0.0003-20261206T193135Z.json` (`fbf691bf13`) | identical |
| dermatology: ISIC 2018 one-time evaluation | `holdout_isic2018.json` (`fbf691bf13`) | identical |

## Re-run 2026-12-05 (code `b16f1ca75d`)

Datasets: cdc_binary; COVID: no. Python 3.14.10. Numbers must match exactly; only run ids, timestamps, code commit and timings (fields ending in `seconds`) are ignored.

| Check | Committed record (code) | Result |
|---|---|---|
| cdc_binary: frozen split | `split_seed20261130.json` (``) | identical |
| cdc_binary: development CV | `cdc_binary-20261130T174522Z.json` (`24da7673b8`) | **differs** (12 fields, numbers only; max relative difference 9.7e-14) |
| cdc_binary: D5 final test | `final_test_seed20261130.json` (`8cef615f27`) | **differs** (2 fields, numbers only; max relative difference 4.4e-16) |
| cdc_binary: descriptive (dev rows) | `descriptive_dev_seed20261130.json` (`c60cfa191e`) | identical |
| cdc_binary: SHAP (dev rows) | `shap_dev_seed20261130.json` (`008171f25b`) | identical |

## Re-run 2026-12-03 (code `a42ffc49b6`)

Datasets: pima, early_stage; COVID: yes. Python 3.14.10. Numbers must match exactly; only run ids, timestamps, code commit and timings (fields ending in `seconds`) are ignored.

| Check | Committed record (code) | Result |
|---|---|---|
| pima: frozen split | `split_seed20261130.json` (``) | identical |
| pima: development CV | `pima-20261130T174204Z.json` (`24da7673b8`) | identical |
| pima: D5 final test | `final_test_seed20261130.json` (`8cef615f27`) | identical |
| pima: descriptive (dev rows) | `descriptive_dev_seed20261130.json` (`c60cfa191e`) | identical |
| pima: SHAP (dev rows) | `shap_dev_seed20261130.json` (`bf0176689a`) | identical |
| early_stage: frozen split | `split_seed20261130.json` (``) | identical |
| early_stage: development CV | `early_stage-20261130T174324Z.json` (`24da7673b8`) | identical |
| early_stage: D5 final test | `final_test_seed20261130.json` (`8cef615f27`) | identical |
| early_stage: descriptive (dev rows) | `descriptive_dev_seed20261130.json` (`c60cfa191e`) | identical |
| early_stage: SHAP (dev rows) | `shap_dev_seed20261130.json` (`bf0176689a`) | identical |
| covid: WHO forecasting | `who_weekly_report.json` (`ea34c84390`) | identical |
