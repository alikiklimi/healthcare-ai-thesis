# WP9 survey: COVID-19, anonymous analytics and forecasting (feasibility)

**Date:** 2026-12-03 · **Status:** W1–W7 APPROVED by Alice on 2026-12-03 (decisions #32–#38). Supervisor sign-off pending. Nothing downloaded, nothing analysed yet.
**Purpose:** Decide how the proposal's COVID-19, "anonymous analysis / disease-related percentages by age" and forecasting items enter the dissertation. They must be implemented, or the deferral recorded, with supervisor approval (`DEFINITION_OF_DONE.md` Gate 4; `MASTER_ROADMAP.md` "conditional scope"). They are not silently dropped.

Facts are marked **VERIFIED** (read on the publisher's own page on 2026-12-02/03) or **TO_VERIFY** (secondary sources only; not to be cited until checked). Research prototype: no clinical or public-health claim follows from anything here.

## 1. What the proposal commits to, and the constraints

- **Proposal (as summarised in `PROJECT_CONTEXT.md`):**
  - COVID-19 as an example disease alongside diabetes;
  - "anonymous analysis and predictions of disease-related percentages by age";
  - forecasting.

  The app must not diagnose.
- **Core vs conditional (`MASTER_ROADMAP.md`):** COVID-19 classification, anonymous age/disease statistics and forecasting are *conditional on evidence and supervisor sign-off*.
- **Protocol constraints (`MASTER_PROMPT.md`):**
  - no patient data;
  - no fabricated longitudinal series;
  - forecasting only with suitable longitudinal data and a defensible target (`PROJECT_CONTEXT.md`).
- **Time:** the plan has weeks 17–18 for this (≈ 20 h). WP9 carries 8 of 100 progress points.
- **Compute:** the machine is busy with dermatology training until about 2026-12-04. Everything proposed here is light (seconds to minutes of CPU).

## 2. Candidate data sources

| Source | Content | Licence / terms | Status | Fit |
|---|---|---|---|---|
| **WHO COVID-19 dashboard** (data.who.int) | Reported cases and deaths by country, with daily date attribution available as a download | **CC BY 4.0** plus additional terms: arbitration; no de-anonymising; no implied WHO endorsement; WHO may modify or discontinue (VERIFIED, About page). Required citation (VERIFIED): "World Health Organization 2023 data.who.int, WHO Coronavirus (COVID-19) dashboard > More resources [Dashboard]." | Since August 2023 member states report **weekly**. "A number of countries have stopped reporting or changed their frequency" (VERIFIED, About page) | **Recommended** for descriptive analytics and forecasting. Aggregate, official, no individual records |
| **Our World in Data COVID-19** | Compiled cases/deaths (from WHO since 8 Mar 2023), vaccinations, testing and more | **CC BY 4.0** for OWID's own data; third-party data under the original terms (VERIFIED, repo `public/data/README.md`) | GitHub repo **archived 24 Mar 2026**, data last updated there **19 Aug 2024**. Cases/deaths continue via OWID's catalog (VERIFIED). Testing stopped June 2022; hospitalisations no longer updated (VERIFIED) | Alternative or convenience source. Cases/deaths duplicate WHO, so cite WHO as the origin |
| **iMEdD Lab (Greece)** | Greek cases, deaths, intubated patients and tests by region, from EODY reports. "Does not contain data regarding the age, gender, nationality of patients" (VERIFIED) | **CC BY-NC**; "use … for any commercial or medical purpose is strictly prohibited" (VERIFIED, repo README) | No last-update date stated (TO_VERIFY) | Optional, for Greek context. The "no medical purpose" clause fits a research prototype only if it is phrased carefully |
| **Mexico, Dirección General de Epidemiología open data** | De-identified individual records of people tested, with **age, sex, diabetes, obesity, hypertension**, test result and outcome (TO_VERIFY; secondary sources) | Probably federal "Libre Uso MX" (attribution only) (TO_VERIFY: datos.gob.mx returned HTTP 403) | Weekly historical ZIPs to at least 2024 (TO_VERIFY) | **Only candidate** for a COVID *classification* task linked to diabetes. Individual-level, so it needs a privacy/ethics note and supervisor approval |
| **Israeli Ministry of Health "tested individuals"** | 8–10 binary features: symptoms, sex, age ≥ 60, contact; used by Zoabi et al. (2021, *npj Digit. Med.* 4:3) | TO_VERIFY (data.gov.il/dataset/covid-19 returned HTTP 404) | 2020 data. Symptom reporting was more complete for positives, and smell/taste were not recorded (paper) | Not recommended: the source can't be verified, and the label/feature bias is documented |
| **Existing datasets (Pima, CDC BRFSS 2015, Early Stage)** | Already registered (`DATASET_REGISTRY.md`). Age: Pima (years), CDC (13 age bands; mapping to `_AGEG5YR` TO_VERIFY against the BRFSS codebook), Early Stage (years). BMI: Pima and CDC; Early Stage has only a yes/no `Obesity` symptom | As registered (Kaggle/UCI and CDC licence review pending, decision #21) | Local, checksummed. **The CDC file has no survey-weight column** (VERIFIED locally: 22 columns) | **Recommended** for the age/BMI statistics. No new download needed |

## 3. Proposed analyses

### 3a. Anonymous age/BMI statistics (core; recommended)

The proposal's "disease-related percentages by age" becomes **descriptive sample statistics** from data already in the repository:

- **CDC BRFSS 2015:** the proportion with `Diabetes_binary = 1` by age band, by BMI category (WHO bands: < 18.5, 18.5–24.9, 25–29.9, ≥ 30) and by age × BMI. Each comes with a 95% Wilson interval and the count.
- **Pima, Early Stage:** age and BMI distributions by outcome. These are small, selected samples, so they are shown as descriptions only.
- **Development rows only**, so the frozen test sets stay untouched even descriptively.

Wording rules:

- "Proportion in this sample", never "prevalence in the population". The Kaggle CDC file has no survey weights, so weighted population estimates are impossible.
- Never "your risk". The numbers describe groups, not individuals.

"Anonymous" is met because only aggregate counts are produced. The app collects and stores nothing.

### 3b. COVID-19 descriptive analytics + forecasting feasibility (recommended scope for "COVID" and "forecasting")

- **Data:** WHO weekly reported cases (and deaths) for Greece, plus one or two comparison countries. Restrict to a window with consistent reporting, for example March 2020 to the change to weekly reporting in August 2023. Document every gap and reporting change.
- **Descriptive:** time-series plots, waves and reporting artefacts.
- **Forecasting:**
  - Horizon 1–4 weeks of reported cases (log scale).
  - Baselines: naive (last value) and seasonal-naive / drift.
  - Candidates: exponential smoothing or a small lag-feature regression.
  - **Evaluation by rolling-origin (time-series) cross-validation only**, never random splits. Metrics MAE and MASE against the naive baseline.
  - Method reference: Hyndman & Athanasopoulos, *Forecasting: Principles and Practice* (3rd ed., OTexts), time-series cross-validation (TO_VERIFY edition/section before citing).
- **Honest framing:** this forecasts a *reported count series*, which reflects testing and reporting policy as much as infections. It is a methods exercise, not an epidemiological model and not a public-health tool. If no model beats the naive baseline, that is reported as the result.

### 3c. COVID-19 individual-level classification (optional; not recommended now)

Possible only with the Mexican open data (age + diabetes + obesity → test positivity or outcome). It would reuse the diabetes harness: frozen split, nested CV, PR-AUC, one-time test.

Reasons not to do it now:

- licence and data dictionary unverified;
- individual-level health records need a privacy note;
- outcome labels are shaped by who got tested;
- it would be a third full tabular benchmark, about 1–2 weeks of work.

If the supervisor requires COVID *classification*, this is the candidate. Otherwise it is recorded as a justified deferral.

## 4. Risks and limitations

- Reported COVID counts depend on testing and reporting. Since August 2023 the reporting is weekly and incomplete, so forecasts would be biased by policy changes.
- The WHO terms let WHO modify the data, so **pin a download date and SHA-256 checksum** in the registry, as for the other datasets.
- The CDC statistics are unweighted and from one year (2015). They are not current and not representative of the US population.
- Any app display needs the same non-diagnostic disclaimer as the diabetes and dermatology demos.

## 5. Effort and compute

| Item | Effort | CPU |
|---|---|---|
| 3a age/BMI statistics + tests + tables/figures | ≈ 1 session | seconds |
| 3b WHO download + registry + descriptive + forecasting with rolling-origin CV | ≈ 2 sessions | minutes |
| Optional app page (aggregate charts only) | ≈ 1 session | — |
| 3c COVID classification (if required) | ≈ 1–2 weeks | ≈ 1 h |

## 6. Proposed decisions (for Alice; supervisor sign-off required)

| # | Proposal | Recommendation |
|---|---|---|
| **W1** | "Disease-related percentages by age" = descriptive, unweighted sample proportions (with 95% Wilson CIs) by age band and BMI band from CDC BRFSS 2015 **development rows**, plus distributions for Pima and Early Stage. No risk or prevalence claims | **Approve** |
| **W2** | COVID-19 enters the thesis as descriptive analytics and a forecasting-feasibility study on **WHO weekly reported cases** (CC BY 4.0, cited as required), Greece plus comparison countries, with a fixed time window | **Approve** |
| **W3** | Forecasting is evaluated only with rolling-origin CV against naive baselines, using MAE and MASE. "No better than naive" is an acceptable, reportable result | **Approve** |
| **W4** | Approve downloading **one** WHO CSV, checksummed and registered in `DATASET_REGISTRY.md`. No other COVID download | **Approve** when 3b starts |
| **W5** | COVID-19 *individual-level classification* is **deferred**, justified in the dissertation (data access, privacy, label bias, time). The Mexican open data are named as the route if the supervisor requires it | **Approve deferral**, pending the supervisor |
| **W6** | Dependencies: implement baselines, exponential smoothing and lag regression with numpy/pandas/scikit-learn (already pinned). Add `statsmodels` only if a model needs it, with a recorded decision | **Approve** |
| **W7** | Optional app page showing only the aggregate W1/W2 charts with the disclaimer. Nothing user-specific | Decide after W1–W3 |

## 7. Ελληνική σύνοψη για την Αλίκη

Η πρόταση αναφέρει τρία πράγματα: COVID-19, «ανώνυμα ποσοστά ασθενειών ανά ηλικία» και προβλέψεις. Προτείνω τα εξής:

1. **Ποσοστά ανά ηλικία και BMI:** τα υπολογίζουμε από τα δεδομένα CDC που ήδη έχουμε, μόνο από τις γραμμές ανάπτυξης. Είναι περιγραφικά ποσοστά του δείγματος με διαστήματα εμπιστοσύνης, όχι πληθυσμιακός επιπολασμός και όχι «ο δικός σου κίνδυνος».
2. **COVID-19:** χρησιμοποιούμε τα επίσημα εβδομαδιαία δεδομένα κρουσμάτων του ΠΟΥ (άδεια CC BY 4.0) για την Ελλάδα. Κάνουμε περιγραφική ανάλυση και μια μελέτη πρόβλεψης, με σωστή χρονική αξιολόγηση και σύγκριση με απλή «αφελή» πρόβλεψη.
3. **Ταξινόμηση ασθενών με COVID:** προτείνω να αναβληθεί με αιτιολόγηση, γιατί υπάρχουν ζητήματα άδειας, ιδιωτικότητας και μεροληψίας στα δεδομένα. Αν ο επιβλέπων την απαιτήσει, υπάρχει υποψήφιο σύνολο δεδομένων από το Μεξικό.

Δεν έχει κατέβει και δεν έχει αναλυθεί τίποτα. Χρειάζεται η έγκρισή σου για τις αποφάσεις W1–W7, και τελικά του επιβλέποντα.

## Sources

- WHO COVID-19 dashboard, About: https://data.who.int/dashboards/covid19/about
- WHO dataset terms: https://data.who.int/redirect-pages/footer/learn-more/terms-and-conditions
- Our World in Data COVID-19 repository and data README: https://github.com/owid/covid-19-data ; https://github.com/owid/covid-19-data/blob/master/public/data/README.md
- OWID, future updates of COVID-19 data: https://ourworldindata.org/future-updates-data-covid
- iMEdD Lab open data: https://github.com/iMEdD-Lab/open-data
- Zoabi, Deri-Rozov & Shomron (2021), *npj Digital Medicine* 4:3: https://pmc.ncbi.nlm.nih.gov/articles/PMC7782717
- Mexico DGE open data (TO_VERIFY), example historical files listed in: https://www.gob.mx/cms/uploads/attachment/file/914274/datos_abiertos_historicos_2024.pdf
- CDC Diabetes Health Indicators (UCI listing): https://archive.ics.uci.edu/dataset/891
