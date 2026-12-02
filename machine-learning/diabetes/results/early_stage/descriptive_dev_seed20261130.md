# Descriptive statistics: `early_stage` (development rows)

**Status:** DESCRIPTIVE (W1, decision #32). Unweighted sample proportions on development rows; not population prevalence, not individual risk. Research prototype.

- Rows described: 416 (development only; split `split_seed20261130.json` verified)
- Outcome: `class` = 1. Proportions are unweighted, with 95% Wilson intervals; bands with fewer than 10 rows are suppressed
- Code `c60cfa191e`
- Sample: A collected clinical questionnaire sample (see DATASET_REGISTRY.md). The outcome share reflects how the sample was assembled, not prevalence. Exact duplicate rows are counted as rows.

## Overall

| Group | Rows | Outcome = 1 | Proportion [95% CI] |
|---|---|---|---|
| all | 416 | 256 | 61.5% [56.8, 66.1] |

## By age band

| Band | Rows | Outcome = 1 | Proportion [95% CI] |
|---|---|---|---|
| <30 | 19 | 8 | 42.1% [23.1, 63.7] |
| 30-39 | 83 | 56 | 67.5% [56.8, 76.6] |
| 40-49 | 129 | 74 | 57.4% [48.7, 65.6] |
| 50-59 | 105 | 65 | 61.9% [52.4, 70.6] |
| 60+ | 80 | 53 | 66.2% [55.4, 75.7] |

## By reported obesity (yes/no)

| Band | Rows | Outcome = 1 | Proportion [95% CI] |
|---|---|---|---|
| no | 338 | 200 | 59.2% [53.9, 64.3] |
| yes | 78 | 56 | 71.8% [61.0, 80.6] |

## Age by outcome

| Outcome | Rows | Mean (SD) | Median [IQR] |
|---|---|---|---|
| negative | 160 | 47.9 (11.8) | 46.0 [40.0, 57.0] |
| positive | 256 | 49.3 (12.2) | 48.0 [39.8, 57.2] |
