# Descriptive statistics: `pima` (development rows)

**Status:** DESCRIPTIVE (W1, decision #32). Unweighted sample proportions on development rows; not population prevalence, not individual risk. Research prototype.

- Rows described: 614 (development only; split `split_seed20261130.json` verified)
- Outcome: `Outcome` = 1. Proportions are unweighted, with 95% Wilson intervals; bands with fewer than 10 rows are suppressed
- Code `c60cfa191e`
- Sample: A specific, selected population (see DATASET_REGISTRY.md); small sample, so intervals are wide.

## Overall

| Group | Rows | Outcome = 1 | Proportion [95% CI] |
|---|---|---|---|
| all | 614 | 214 | 34.9% [31.2, 38.7] |

## By age band

| Band | Rows | Outcome = 1 | Proportion [95% CI] |
|---|---|---|---|
| <30 | 314 | 66 | 21.0% [16.9, 25.9] |
| 30-39 | 139 | 67 | 48.2% [40.1, 56.4] |
| 40-49 | 94 | 50 | 53.2% [43.2, 63.0] |
| 50-59 | 43 | 25 | 58.1% [43.3, 71.6] |
| 60+ | 24 | 6 | 25.0% [12.0, 44.9] |

## By BMI band

| Band | Rows | Outcome = 1 | Proportion [95% CI] |
|---|---|---|---|
| <18.5 | <10 | suppressed | — |
| 18.5-<25 | 85 | 5 | 5.9% [2.5, 13.0] |
| 25-<30 | 140 | 32 | 22.9% [16.7, 30.5] |
| >=30 | 379 | 176 | 46.4% [41.5, 51.5] |

## Age by outcome

| Outcome | Rows | Mean (SD) | Median [IQR] |
|---|---|---|---|
| negative | 400 | 31.2 (11.5) | 27.0 [23.0, 37.0] |
| positive | 214 | 36.6 (10.7) | 36.0 [28.0, 43.8] |

## BMI by outcome

| Outcome | Rows | Mean (SD) | Median [IQR] |
|---|---|---|---|
| negative | 394 | 30.8 (6.6) | 30.1 [25.4, 35.4] |
| positive | 213 | 35.6 (6.8) | 34.4 [31.0, 39.1] |

BMI recorded as 0 (missing) in 7 development rows; excluded from BMI tables.
