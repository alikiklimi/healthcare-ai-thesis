# Dataset Registry — Versioned Research Decisions

**Status: CANDIDATES — no dataset approved for redistribution or clinical deployment.** Record chosen local source hashes after downloads; do not include raw files in Git. For each dataset, preserve exact target semantics, collection population, license and access date.

| ID | Dataset | Observed size | Actual download source (2026-11-30) | Decision / blockers |
|---|---|---|---|---|
| `pima` | Pima Indians Diabetes | 768 rows, 8 features | Kaggle re-upload: https://www.kaggle.com/datasets/kumargh/pimaindiansdiabetescsv (canonical reference: https://www.openml.org/d/37) | Third-party mirror, not the original source. Not proven identical to the file used for Experiment 0. Ethical provenance/redistribution review pending. |
| `cdc` | CDC Diabetes Health Indicators (BRFSS 2015, cleaned) | 253,680 rows, 21 features (+ 70,692-row 50/50 file) | **Kaggle** (Alex Teboul): https://www.kaggle.com/datasets/alexteboul/diabetes-health-indicators-dataset — **not** the UCI page (https://archive.ics.uci.edu/dataset/891) previously listed | Choose target: 3-class `Diabetes_012` or binary `Diabetes_binary`. In this binary file prediabetes is coded **negative** (see record). Verify Kaggle licence and underlying CDC terms. |
| `early_stage` | Early Stage Diabetes Risk Prediction | 520 rows, 16 features | UCI: https://archive.ics.uci.edu/dataset/529/early+stage+diabetes+risk+prediction+dataset | UCI lists CC BY 4.0 (re-confirm on page); include attribution. Label mapping recorded below. |

Note: the local zip `UCI CDC Diabetes Health Indicator.zip` was named by the user; its content came from the Kaggle URL above, not UCI.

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

## Acquisition records (observed 2026-11-30)

Values below were measured from the local files. Fields marked `TO_VERIFY` were **not** checked against the source page and must not be cited as fact. Local layout: `data/raw/<id>/` (git-ignored); original zips in `data/raw/_downloads/`; checksums in `data/raw/SHA256SUMS`. Download date taken from local file timestamps (Europe/Athens, UTC+2).

```yaml
id: pima
source_url: https://www.kaggle.com/datasets/kumargh/pimaindiansdiabetescsv
source_type: third-party Kaggle re-upload
source_dataset_version: TO_VERIFY  # Kaggle version number on the page
accessed_local: 2026-11-30
original_citation: TO_VERIFY  # commonly cited: Smith et al. (1988), ADAP; confirm before citing
license_or_terms: REVIEW_REQUIRED
redistribution_allowed: false
download_archive: "pima indians diabetes.zip"
archive_sha256: e54a0185eab1704bfbec12138c6794cfa33e58c1802e7d9110e034cbca9f7069
local_filename: pima/pima-indians-diabetes.csv
sha256: c1e0f7d59d2e366cff1ab9fee1796e1e381ea5da64c6d96ef4baabf1eda5f238
format: headerless CSV, CRLF line endings, no trailing newline on last row
row_count: 768
column_order: [Pregnancies, Glucose, BloodPressure, SkinThickness, Insulin, BMI, DiabetesPedigreeFunction, Age, Outcome]  # assigned by train_pima.py; file has no header
target: Outcome
class_counts: {0: 500, 1: 268}
positive_label: 1
experiment0_link: VERIFIED 2026-11-30 — byte-identical (same sha256) to diabetesML/pima-indians-diabetes.csv in the user's original training project
split_policy: TO_BE_APPROVED
research_status: provisional
```

```yaml
id: cdc
source_url: https://www.kaggle.com/datasets/alexteboul/diabetes-health-indicators-dataset
source_type: Kaggle derivative of CDC BRFSS 2015 survey
source_dataset_version: TO_VERIFY
accessed_local: 2026-11-30
original_citation: TO_VERIFY  # Kaggle dataset author + CDC BRFSS 2015
license_or_terms: REVIEW_REQUIRED  # Kaggle licence and CDC terms
redistribution_allowed: false
download_archive: "UCI CDC Diabetes Health Indicator.zip"  # user-assigned name; source is Kaggle
archive_sha256: ecbd65727a3b9b730bfd3ba547a181767522f1188fb16077e885945c1030f046
files:
  - name: cdc/diabetes_012_health_indicators_BRFSS2015.csv
    sha256: a971809d0786d2d7d7f6070f83dfe8af9d860ea33a79e0e2701c8a49f78f9861
    rows: 253680
    target: Diabetes_012
    class_counts: {0.0: 213703, 1.0: 4631, 2.0: 35346}
    label_semantics: TO_VERIFY  # expected 0=no diabetes, 1=prediabetes, 2=diabetes
  - name: cdc/diabetes_binary_health_indicators_BRFSS2015.csv
    sha256: 19f367e3e3350768f0c144c5d73ee5b355f67a57eaaa86ca7bd8aec594d8b1d0
    rows: 253680
    target: Diabetes_binary
    class_counts: {0.0: 218334, 1.0: 35346}
    observed_mapping: "0 = 213703 + 4631 (012 classes 0 and 1); 1 = 35346 (012 class 2) — prediabetes is grouped with NEGATIVE"
  - name: cdc/diabetes_binary_5050split_health_indicators_BRFSS2015.csv
    sha256: 873128ba0264d66a8b09bb6158f21fd4bedc10459d1ed5ecad3b94167a9539b4
    rows: 70692
    target: Diabetes_binary
    note: artificially balanced subset; class prevalence is not representative — not suitable for prevalence-sensitive metrics
features: [HighBP, HighChol, CholCheck, BMI, Smoker, Stroke, HeartDiseaseorAttack, PhysActivity, Fruits, Veggies, HvyAlcoholConsump, AnyHealthcare, NoDocbcCost, GenHlth, MentHlth, PhysHlth, DiffWalk, Sex, Age, Education, Income]
target_choice: TO_BE_APPROVED  # D1 decision with supervisor
split_policy: TO_BE_APPROVED
research_status: provisional
```

### CDC feature coding (verified 2026-12-03)

The Kaggle file recodes BRFSS 2015 answers. These codings are confirmed by three checks:
- **CDC codebook:** "BRFSS 2015 Codebook Report", <https://www.cdc.gov/brfss/annual_data/2015/pdf/codebook15_llcp.pdf>, dated August 23, 2016, 137 pages, read 2026-12-03, PDF SHA-256 `238bdeecb39c35e871384473cb24c02e3866e4f719da8fcf42154a35c051faca`. The original codes are quoted below with page numbers.
- **UCI metadata:** the API description of dataset 891, <https://archive.ics.uci.edu/api/dataset?id=891>, read 2026-12-03, which describes this derived file.
- **Our file:** the value frequencies in the local file match both.

| Feature | Value in the file | BRFSS 2015 source (codebook page) | Agreement check |
|---|---|---|---|
| GenHlth | 1 = excellent, 2 = very good, 3 = good, 4 = fair, 5 = poor (higher = worse self-rated health) | GENHLTH, same codes; 7 "Don't know" and 9 "Refused" are absent from the file (p. 13) | File shares 17.9 / 35.1 / 29.8 / 12.4 / 4.8% follow the codebook's 17.2 / 32.9 / 31.0 / 13.4 / 5.3% |
| MentHlth, PhysHlth | days in the past 30 that mental / physical health was not good, 0–30 | MENTHLTH, PHYSHLTH: 1–30 days, 88 = "None" (p. 13) | 0 = "None": file 69.3% / 63.1% zeros vs codebook 68.2% / 62.1% "None" |
| Sex | 0 = female, 1 = male | SEX: 1 = Male, 2 = Female (p. 22) | UCI: "0 = female 1 = male"; file 56.0% zeros vs codebook 57.7% female |
| Education | 1 = never attended school or only kindergarten … 6 = college 4 years or more (higher = more education) | EDUCA 1–6; 9 "Refused" absent (p. 22) | UCI: "EDUCA … scale 1-6" |
| Income | 1 = less than $10,000 … 8 = $75,000 or more (higher = more income) | INCOME2 1–8; 77 and 99 absent (p. 26) | UCI: "INCOME2 … scale 1-8" |
| Age | 1 = 18–24, 5-year bands, 13 = 80 or older | _AGEG5YR (calculated-variables document; verified W1) | UCI: "13-level age category (_AGEG5YR)" |
| Binary features (HighBP, HighChol, CholCheck, Smoker, Stroke, HeartDiseaseorAttack, PhysActivity, Fruits, Veggies, HvyAlcoholConsump, AnyHealthcare, NoDocbcCost, DiffWalk) | 0 = no, 1 = yes | Calculated or recoded BRFSS variables | UCI descriptions |
| BMI | body-mass index, whole numbers | _BMI5 (verified W1) | — |

**Known documentation conflict:**
- UCI describes `Diabetes_binary` as "0 = no diabetes 1 = prediabetes or diabetes".
- In the local file, the positive class is diabetes only. Its 35,346 positives equal exactly `Diabetes_012` class 2, so prediabetes is negative (see `observed_mapping` above).
- Use the file's actual coding, and cite the conflict if UCI is cited.

```yaml
id: early_stage
source_url: https://archive.ics.uci.edu/dataset/529/early+stage+diabetes+risk+prediction+dataset
source_type: UCI Machine Learning Repository
source_dataset_version: TO_VERIFY
accessed_local: 2026-11-30
original_citation: TO_VERIFY  # use the citation shown on the UCI page
license_or_terms: CC BY 4.0 per earlier registry note — re-confirm on UCI page
redistribution_allowed: false  # until licence and attribution confirmed
download_archive: early+stage+diabetes+risk+prediction+dataset.zip
archive_sha256: 67594c0f11257688b57493798e70737b7156ba37a2e6ac75507ae3a35221a388
local_filename: early_stage/diabetes_data_upload.csv
sha256: 7889d9d0beb7dd1ccc58da99f72763f16afb259b5dbbaa086f8195366ff66137
format: CSV with header
row_count: 520
columns: [Age, Gender, Polyuria, Polydipsia, sudden weight loss, weakness, Polyphagia, Genital thrush, visual blurring, Itching, Irritability, delayed healing, partial paresis, muscle stiffness, Alopecia, Obesity, class]
target: class
class_counts: {Positive: 320, Negative: 200}
positive_label: Positive
split_policy: TO_BE_APPROVED
research_status: provisional
```

## Non-negotiable source checks

- Confirm full original citation (authors/year/DOI if any), actual source URL and download version.
- Clarify missing values/zero coding, population selection, labeling process, survey design and possible duplication.
- Audit license and any privacy/consent concerns, especially for Pima. Public access is not equivalent to redistribution permission.
- For CDC, explicitly name the target column chosen. Never say a CDC label is equivalent to Pima's `Outcome`. In the downloaded Kaggle binary file, prediabetes is coded negative (observed 2026-11-30); a "prediabetes + diabetes = positive" target would have to be derived from `Diabetes_012` and documented.
- Preserve original downloadable file checksum and a reproducible extraction/cleaning script.
- Store local raw inputs in ignored folders. Provide scripts/instructions to obtain approved copies; never silently fetch/download inside CI.

## Dermatology / COVID / forecasting placeholders

No image, COVID or time-series dataset has yet been formally approved. Before work, add separate records for source, exact task, permissions, identifiers/split group, image modality, target definition and validation approach. Avoid smartphone photos with a dermoscopy-only model unless explicitly studied and validated. For forecasting, require a real timestamped sequence and a backtesting baseline.

## Dermatology acquisition record (observed 2026-12-01)

Approved as decision #22 (S1, Alice; supervisor pending). Downloaded 2026-12-01 from the official Harvard Dataverse record, using the Dataverse access API with `format=original`. Every file's MD5 matched the checksum Dataverse publishes. SHA-256 values are recorded in `data/raw/SHA256SUMS`. Not downloaded: `HAM10000_segmentations_lesion_tschandl.zip` and `ISIC2018_Task3_Test_NatureMedicine_AI_Interaction_Benefit.tab`, which are not needed. Audit: `docs/claude/DERMATOLOGY_DATA_AUDIT.md`.

```yaml
id: ham10000
source_url: https://doi.org/10.7910/DVN/DBW86T   # Harvard Dataverse, version 4.0 (released 2023-02-07)
citation: Tschandl P, Rosendahl C, Kittler H. The HAM10000 dataset... Sci Data 5, 180161 (2018). doi:10.1038/sdata.2018.161
license: CC BY-NC 4.0   # VERIFIED: Dataverse terms of use, read via API 2026-12-01
modality: dermoscopy, JPEG 600x450 RGB (all files)
files:
  - _downloads/ham10000/HAM10000_images_part_1.zip   # sha256 6202a599129c2efe81c25aea8586d422eeda8a4fae5df49dd7b7bbf956d419db
  - _downloads/ham10000/HAM10000_images_part_2.zip   # sha256 9677f30118c21ecc667a147de369d89acb25efab046fd32f6b13ad677ce2d6d0
  - ham10000/HAM10000_metadata.csv                   # sha256 de17ec44cb25ea9c3f6378ba18d69224c740afd62e86ec2edc6a894d6aa663d3
local_extracted: data/raw/ham10000/images/ (10,015 files)
images: 10015
lesions: 7470          # lesion_id; 1–6 images per lesion; no lesion has conflicting dx
target: dx             # akiec, bcc, bkl, df, mel, nv, vasc
class_counts_images: {nv: 6705, mel: 1113, bkl: 1099, bcc: 514, akiec: 327, vasc: 142, df: 115}
class_counts_lesions: {nv: 5403, bkl: 727, mel: 614, bcc: 327, akiec: 228, vasc: 98, df: 73}
label_source_dx_type: {histo: 5340, follow_up: 3704, consensus: 902, confocal: 69}
sources_dataset_column: {vidir_molemax: 3954, vidir_modern: 3363, rosendahl: 2259, vienna_dias: 439}
split_group: lesion_id, with HAM_0000140 and HAM_0004919 merged (near-identical images; see audit)
split_policy: decision #24 (lesion-aware); split not yet frozen
research_status: development set
```

```yaml
id: isic2018_task3_test
source_url: https://doi.org/10.7910/DVN/DBW86T   # same Dataverse record and terms
license: CC BY-NC 4.0 (same record)
files:
  - _downloads/ham10000/ISIC2018_Task3_Test_Images.zip          # sha256 6d4a435da5daf9e0e9f53753ffe7550aa893f32e473d34fc4e71ad13fe3bcf44
  - ham10000/ISIC2018_Task3_Test_GroundTruth.csv                # sha256 40ec93c1a1264586cd1a3b636b2fbc2c46c7c4c17eb5c05115939c045ffa7896
local_extracted: data/raw/ham10000/isic2018_test_images/ (1,511 files)
label_rows: 1512; usable_images: 1511   # ISIC_0035068 (nv, no metadata) has a label but no image in the archive
lesions: 1223 (HAMTEST_ ids; separate id space from HAM_, so no id-level link to training lesions)
class_counts_images: {nv: 909, bkl: 217, mel: 171, bcc: 93, df: 44, akiec: 43, vasc: 35}
sources_dataset_column: {vidir_molemax: 495, vidir_modern: 414, external: 316, rosendahl: 267, vienna_dias: 19, missing: 1}
role: one-time external hold-out (decision #22). NOT opened for any modelling; only the integrity and duplicate audit has read it
research_status: held out
```

## COVID-19 acquisition record (observed 2026-12-02)

Approved as decision #35 (W3 data source). Downloaded once, 2026-12-02T22:22:13Z, directly from WHO's public dashboard file. Stored at `data/raw/who_covid/` (git-ignored); SHA-256 also in `data/raw/SHA256SUMS`. Used by `machine-learning/covid` (decisions #33, #34, #37), which refuses any other file version.

```yaml
dataset_id: who_covid_weekly
title: "WHO COVID-19 dashboard — weekly COVID-19 cases and deaths by date reported to WHO"
source_page: "https://data.who.int/dashboards/covid19/more-resources"
download_url: "https://srhdpeuwpubsa.blob.core.windows.net/whdh/COVID/WHO-COVID-19-global-data.csv"
downloaded_utc: "2026-12-02T22:22:13Z"
local_path: "data/raw/who_covid/WHO-COVID-19-global-data.csv"
sha256: "fcea1e8b168c99b69aa611ca46e486c51f04a88e27e92c1d7b07f033ab9951ce"
bytes: 3986709
lines: 85921  # including header
columns: [Date_reported, Country_code, Country, WHO_region, New_cases, Cumulative_cases, New_deaths, Cumulative_deaths]
granularity: "one row per country per week; every Date_reported is a Sunday"
license: "CC BY 4.0, with WHO's additional terms on the dashboard"
required_citation: "World Health Organization 2023 data.who.int, WHO Coronavirus (COVID-19) dashboard > More resources [Dashboard]."
personal_data: none  # national aggregates
target_used: "log(1 + New_cases) per country (forecast); New_deaths described only"
quality_notes:
  - "Empty cells mean not reported; never treated as 0 except before a country's first report."
  - "Country code 'NA' is Namibia, so it is read as text, not as missing."
  - "Negative weekly values are retrospective corrections: 18 rows of New_cases and 13 of New_deaths in this version, none for GR/IT/PT/BG, and none inside the analysed windows for MK. Checked per analysed series and refused there."
  - "BG has a missing New_cases week (2022-08-28) inside the primary window, so BG was replaced by MK (completeness rule; see covid_ml/run.py)."
  - "WHO revises past weeks, so results hold for this file version only."
  - "Counts reflect testing and reporting policy; from August 2023 many countries reported less often."
research_status: approved_for_W2_W3
```
