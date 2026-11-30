# Dataset Registry — Versioned Research Decisions

**Status: CANDIDATES — no dataset approved for redistribution or clinical deployment.** Record chosen local source hashes after downloads; do not include raw files in Git. For each dataset, preserve exact target semantics, collection population, license and access date.

| ID | Dataset | Known size | Primary source | Decision / blockers |
|---|---|---|---|---|
| `pima` | Pima Indians Diabetes | 768 rows, 8 features | https://www.openml.org/d/37 (verify source version and historical provenance) | PoC used a headerless CSV; reconcile its checksum/version. Ethical provenance/redistribution review pending. |
| `cdc` | CDC Diabetes Health Indicators | 253,680 rows, 21 features | https://archive.ics.uci.edu/dataset/891/cdc+diabetes+health+indicators | Fix file/target choice (binary vs 3-class; binary positive may combine prediabetes + diabetes). Verify underlying source license before redistributing. |
| `early_stage` | Early Stage Diabetes Risk Prediction | 520 rows, 16 features | https://archive.ics.uci.edu/dataset/529/early+stage+diabetes+risk+prediction+dataset | UCI lists CC BY 4.0; include attribution, confirm specific download schema and label mapping. |

## Exact acquisition procedure — to be filled before training

For each dataset create an approved entry containing:

```yaml
id: pima
source_url: TO_BE_VERIFIED
source_dataset_version: TO_BE_VERIFIED
accessed_utc: TO_BE_FILLED
original_citation: TO_BE_VERIFIED
license_or_terms: REVIEW_REQUIRED
redistribution_allowed: false  # only change after legal/source review
local_filename: pima-indians-diabetes.csv
sha256: TO_BE_CALCULATED
row_count: 768
features: [Pregnancies, Glucose, BloodPressure, SkinThickness, Insulin, BMI, DiabetesPedigreeFunction, Age]
target: Outcome
positive_label: 1
split_policy: TO_BE_APPROVED
research_status: provisional
```

The example is not a factual license authorization, approval or file hash.

## Non-negotiable source checks

- Confirm full original citation (authors/year/DOI if any), actual source URL and download version.
- Clarify missing values/zero coding, population selection, labeling process, survey design and possible duplication.
- Audit license and any privacy/consent concerns, especially for Pima. Public access is not equivalent to redistribution permission.
- For CDC, explicitly name the target column chosen. Never say the combined prediabetes/diabetes positive label is equivalent to Pima's `Outcome`.
- Preserve original downloadable file checksum and a reproducible extraction/cleaning script.
- Store local raw inputs in ignored folders. Provide scripts/instructions to obtain approved copies; never silently fetch/download inside CI.

## Dermatology / COVID / forecasting placeholders

No image, COVID or time-series dataset has yet been formally approved. Before work, add separate records for source, exact task, permissions, identifiers/split group, image modality, target definition and validation approach. Avoid smartphone photos with a dermoscopy-only model unless explicitly studied and validated. For forecasting, require a real timestamped sequence and a backtesting baseline.
