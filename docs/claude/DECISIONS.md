# Decisions Log (append-only)

Each entry: date, decision, rationale, who decided, supervisor sign-off status. "Proposed" items are not approved.

| # | Date | Decision | Rationale | Decided by | Supervisor |
|---|---|---|---|---|---|
| 1 | 2026-11-30 | Pin scikit-learn 1.9.1 (backend `>=1.9,<1.10`; ML package exact) | Experiment 0 artifact was trained with 1.9.1; joblib artifacts are version-sensitive | Verified from artifact; user approved PR #11 | n/a (engineering) |
| 2 | 2026-11-30 | Missing/unloadable model → HTTP 503 | Safe failure; never present a crash as a result | User approved PR #11 | n/a (engineering) |
| 3 | 2026-11-30 | CDC source is the Kaggle derivative (alexteboul), not UCI 891 | It is the file actually downloaded; cite what was used | User supplied URLs | Pending |
| 4 | 2026-11-30 | `docs/DATASET_COMPARISON.md` was an empty placeholder; not recreated | Confirmed by user | User | n/a |
| 5 | 2026-11-30 | Experiment 0 kept as a historical PoC; its figures are not reused as formal results | Test set already inspected; protocol requires an untouched test set | User + protocol | Pending |
| 6 | 2026-11-30 | Raw data and archives stay outside Git (`data/`, `*.csv`, `*.zip` ignored) | Licensing/privacy; reproducibility via checksums in the registry | User approved | n/a |

| 7 | 2026-11-30 | **Proposed:** frozen dev/test split per dataset, seed `20261130`, one stratified group-aware fold (~20%) held out | Split fixed before any model comparison; split files make it verifiable | Engineering proposal | Pending |
| 8 | 2026-11-30 | **Proposed:** group identical feature rows for `pima` (no-op) and `early_stage` (269/520 duplicates); not for `cdc_binary` | Early Stage duplicates would leak across folds; CDC duplicates look like distinct respondents (1,566 duplicate patterns have conflicting labels) | Engineering proposal, from observed counts | Pending |
| 9 | 2026-11-30 | **Proposed:** nested CV (outer 5×3, inner 3 for small datasets; outer 5×1, inner 2 for CDC); PR-AUC as inner selection metric | Variability estimate for small data; bounded compute for CDC | Engineering proposal | Pending |
| 10 | 2026-11-30 | **Proposed:** at CDC scale use LinearSVC instead of RBF SVC, and lighter RF/MLP grids | RBF SVM scales quadratically; infeasible at ~200k rows | Engineering proposal | Pending |
| 11 | 2026-11-30 | **Proposed:** MLP = scikit-learn `MLPClassifier` (early stopping) | Same pipeline/CV machinery as baselines; no new heavy dependency. Keras optional later | Engineering proposal | Pending |

| 12 | 2026-11-30 | **Proposed (D4):** two predeclared threshold policies, both reported: `max_f1` and `recall_0.80` (highest threshold reaching recall ≥ 0.80 on training-row out-of-fold scores). Thresholds are never chosen on validation or test rows | Default 0.5 threshold gave very low CDC recall; a recall-oriented policy reflects false-negative burden. 0.80 is illustrative, not a clinical requirement | Engineering proposal | Pending |
| 13 | 2026-11-30 | **Proposed (D4):** assess calibration (ECE, reliability bins) before deciding whether to recalibrate | Avoid adding calibration models unless the evidence shows a need | Engineering proposal | Pending |

## Open decisions (need Alice + supervisor)

- **CDC target:** binary `Diabetes_binary` (diabetes vs. no diabetes + prediabetes), 3-class `Diabetes_012`, or derived (prediabetes + diabetes vs. neither).
- **Primary model-selection metric:** proposed cross-validated PR-AUC (average precision), with recall/specificity reported.
- **Pima test policy:** the Experiment 0 test rows were inspected; new Pima results are reported as development/CV evidence with that limitation.
