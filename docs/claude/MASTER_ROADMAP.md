# 24-Week Master Roadmap and Decision Gates

Planning anchor: **2026-11-15 to approximately 2027-05-02**, assuming a 24-week project and ~10 h/week. Official deadline and supervisor approval are **unverified**. Week numbers are planning sequence, not exact proof of completion. Forecasts are not commitments.

| Weeks | Workstream | Required output | Exit gate |
|---|---|---|---|
| 1–2 (15–29 Nov) | Repository/scaffold, initial research, Experiment 0 | Existing React/FastAPI/ML PoC | Preserve source, record historical results, reconcile Git status |
| 3–4 (30 Nov–13 Dec) | Dataset provenance, research protocol, EDA and preprocessing | Dataset registry, fixed labels/splits, EDA, leakage-safe pipelines | Supervisor-visible protocol and reproducible local run |
| 5–6 (14–27 Dec) | Baseline diabetes models | Dummy + Logistic Regression + trees/ensembles; model metrics | Same-dataset fair comparisons logged |
| 7–8 (28 Dec–10 Jan) | MLP and tuning | Tabular neural network, bounded search, CV variability | No test leakage, trained models reproducible |
| 9–10 (11–24 Jan) | Diabetes final evaluation, SHAP, web integration | Report, model card, tested FastAPI/React demo | Non-diagnostic app and reproducible diabetes findings |
| 11–12 (25 Jan–7 Feb) | Dermatology source selection/EDA + CNN baseline | Class taxonomy, patient/lesion grouping checks, first CNN | Source and usage permission verified |
| 13–14 (8–21 Feb) | Transfer learning / evaluation / Grad-CAM | Baseline vs pretrained CNN comparison | Per-class results, error analysis, limitations |
| 15–16 (22 Feb–7 Mar) | Image API/UI/privacy | Safe file validation, research image demo and tests | No unsupported phone-photo generalization |
| 17–18 (8–21 Mar) | COVID + analytics/forecast feasibility and scoped implementation | Dataset/longitudinal feasibility decision; approved prototype or documented deferral | Supervisor approval for reduced/changed original commitments |
| 19–20 (22 Mar–4 Apr) | Whole-app quality, accessibility, end-to-end testing | Stable feature-complete approved scope | Critical tests pass, regression suite and docs updated |
| 21–22 (5–18 Apr) | Final experiments, dissertation draft/results | Research tables, figures, methodology and discussion | Every claim tied to run/source |
| 23–24 (19 Apr–2 May) | Final editing, reproducibility audit and presentation | Submission-ready documentation/demo/presentation | Independent reproduction instructions reviewed |

## Core scope versus conditional scope

**Core:** diabetes dataset-specific benchmarks, tabular MLP, dermoscopic CNN comparison, research UI, safe model inference, scientific evaluation, reproducibility, citation-quality documentation, dissertation.

**Originally proposed but conditional on evidence and supervisor sign-off:** COVID-19 classification; anonymous age/disease statistics; forecasting and camera photo analysis. These are not silently canceled. Record feasibility and decision in `docs/claude/DECISIONS.md` (create as needed).

## Work allocation

Planning assumption: Monday 3 h, Thursday 3 h, Saturday 4 h. Log actual time. Keep dissertation drafting ongoing rather than delaying until final month.

## Performance targets — interpretation

These are *illustrative stretch aspirations*, not success criteria or promises: Pima accuracy ~75–82% with improved positive recall if feasible; CDC ~75–85% accuracy only if that baseline is informative; Early Stage ~85–95% accuracy may be plausible but very vulnerable to small-sample optimism; dermatology balanced accuracy ~70–85% depends entirely on taxonomy and image source. **Do not hard-code these numbers as pass/fail gates.**

Scientifically meaningful success = pre-registered selection criterion, appropriate baselines, no leakage, reproducibility, uncertainty/error analysis, and honest limitations. A well-documented model with disappointing results is a valid research outcome.

## Progress measurement

Do not treat elapsed weeks as percentage of work complete. For task completion, use documented evidence and milestone acceptance, not subjective percentages. Suggested project gates: diabetes research 35%, dermatology research 60%, approved modules integrated 80%, dissertation first full draft 90%, reviewed submission package 100%. These are **planning milestone labels**, not empirical progress or model-performance scores.

## Dissertation traceability

UEL template chapters: 1 Introduction; 2 Literature Review; 3 Methodology (data/splits/metrics/ethics); 4 Implementation (actual code/screenshots); 5 Results/Evaluation (tables + uncertainties); 6 Discussion/Conclusions (limitations and research-question answers). Log methodology decisions *before* final test results, and provide raw run logs / hashes / artifact instructions for reproduction.
