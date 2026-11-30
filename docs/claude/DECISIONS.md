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

## Open decisions (need Alice + supervisor)

- **CDC target:** binary `Diabetes_binary` (diabetes vs. no diabetes + prediabetes), 3-class `Diabetes_012`, or derived (prediabetes + diabetes vs. neither).
- **Primary model-selection metric:** proposed cross-validated PR-AUC (average precision), with recall/specificity reported.
- **Pima test policy:** the Experiment 0 test rows were inspected; new Pima results are reported as development/CV evidence with that limitation.
