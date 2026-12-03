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

## 2026-12-01 — Approvals recorded (Alice, dissertation owner)

Alice approved all engineering recommendations in `DECISION_MEMO_D1.md` and `DERMATOLOGY_DATASET_SURVEY.md` on 2026-12-01 (in the Claude Code session). **Supervisor sign-off is still pending** for every row below. Earlier "Proposed" rows (#7–#13) are superseded by the matching rows here and stay unchanged above, because this log is append-only.

| # | Date | Decision | Rationale | Decided by | Supervisor |
|---|---|---|---|---|---|
| 14 | 2026-12-01 | **Memo D1:** the CDC target is `Diabetes_binary`. Positive means diabetes; prediabetes is coded negative, and this is stated explicitly. The derived target (prediabetes + diabetes) is allowed as a labelled sensitivity analysis | Already benchmarked. The 3-class option has only 1.8% prediabetes | Alice | Pending |
| 15 | 2026-12-01 | **Memo D2:** cross-validated PR-AUC is the model-selection metric, and the other metrics are always reported (supersedes #9 metric part) | Suits the imbalanced data | Alice | Pending |
| 16 | 2026-12-01 | **Memo D3:** frozen split, seed `20261130`, duplicate grouping for Early Stage, and the nested CV configuration (supersedes #7, #8, #9) | See memo | Alice | Pending |
| 17 | 2026-12-01 | **Memo D4:** two threshold policies, `max_f1` and `recall_0.80`, chosen on training rows only. 0.80 is illustrative (supersedes #12) | See memo | Alice | Pending |
| 18 | 2026-12-01 | **Memo D5, model families:** linear SVM and lighter grids at CDC scale are approved (supersedes #10). **Still OPEN:** whether scikit-learn's `MLPClassifier` meets the "deep learning" requirement (A), or a Keras/PyTorch tabular network is needed (B) (#11) | No single recommendation was given | Alice (partial) | Pending |
| 19 | 2026-12-01 | **Memo D6:** no recalibration for the benchmark; app outputs are called "model scores" (supersedes #13) | Thresholds are chosen on each model's own score scale | Alice | Pending |
| 20 | 2026-12-01 | **Memo D7:** Pima final-test results are reported with an explicit caveat that the data were already seen in Experiment 0. CDC and Early Stage are the primary evidence | The protocol requires an untouched test set | Alice | Pending |
| 21 | 2026-12-01 | **Memo D8:** verify the Kaggle and CDC licence terms before submission | Cite what was used | Alice | Pending |
| 22 | 2026-12-01 | **Survey S1:** HAM10000 for development; ISIC 2018 Task 3 test set as the one-time external hold-out (overlap check required first) | Dermoscopy, CC BY-NC 4.0, has `lesion_id` | Alice | Pending |
| 23 | 2026-12-01 | **Survey S2:** 7-class primary task, plus a predeclared binary malignant-vs-benign view. **Still OPEN:** how actinic keratosis (`akiec`) is treated in the binary view | `akiec` is pre-malignant, so the wording needs the supervisor | Alice (partial) | Pending |
| 24 | 2026-12-01 | **Survey S3:** lesion-aware splits (`lesion_id`), stratified group k-fold, split frozen before any model comparison | Documented duplicate leakage in ISIC data | Alice | Pending |
| 25 | 2026-12-01 | **Survey S4:** a CNN trained from scratch as the baseline, compared with a pretrained CNN (ResNet / EfficientNet) fine-tuned. Weights come from the official model hub only, with checksums | Gate 4 | Alice | Pending |
| 26 | 2026-12-01 | **Survey S5:** PyTorch + torchvision, in a separate `machine-learning/dermatology/` package | CPU and ROCm builds; Grad-CAM support | Alice | Pending |
| 27 | 2026-12-01 | **Survey S6:** local compute only (CPU, plus AMD ROCm if it works). No cloud upload of images without separate approval | Privacy and licence | Alice | Pending |
| 28 | 2026-12-01 | **Survey S7:** optional, time-boxed PAD-UFES-20 domain-shift study that measures the performance drop and never claims phone-photo support | Answers the proposal's camera item honestly | Alice | Pending |

**Open items after this record:** D5/#11 (whether the MLP counts as "deep learning"), the S2 `akiec` treatment, the Pima test policy (now #20), and supervisor sign-off for #14–#28.

| 29 | 2026-12-01 | **Dermatology training budget (CPU):** select training settings (small learning-rate grid, early stopping) on fold 0 only; then run 5-fold CV for the chosen settings of the small CNN from scratch (~20 epochs), ResNet-18 fine-tuned from ImageNet weights (~12 epochs), and frozen ResNet-18 features + linear classifier. EfficientNet-B0 is optional, if time allows. Then refit on all development images and evaluate the ISIC 2018 test set once. | Probe: about 5–6 min per epoch per fold for the small CNN and ResNet-18 on a Ryzen 7 3700X (no usable GPU); full CV of every setting is infeasible; total ≈ 20–25 CPU hours | Alice | Pending |
| 30 | 2026-12-02 | **#18 closed, option A:** scikit-learn's `MLPClassifier` is the tabular neural network. The "deep learning" in the title is met by the dermatology CNNs (#25). No Keras/PyTorch tabular network | MLPs are the standard neural baseline for small tabular data; larger networks rarely help there. Deep learning is used where it suits the data (images). No extra work | Alice | Pending |
| 31 | 2026-12-02 | **D5 go-ahead and protocol:** one-time diabetes test evaluation following the protocol committed in `diabetes_ml/final_eval.py` before any test row was scored:<ul><li>final grid search and refit on all development rows;</li><li>thresholds from development out-of-fold scores;</li><li>every model scored once;</li><li>95% cluster-bootstrap CIs;</li><li>paired comparisons against logreg on PR-AUC and ROC-AUC;</li><li>write-once.</li></ul> | Protocol item 8; decided before results, so it can't be tuned to them. Supervisor sign-off of #14–#20 was not awaited (Alice's choice) | Alice | Pending |
| 32 | 2026-12-03 | **WP9 W1:** "disease-related percentages by age" = descriptive, unweighted sample proportions (95% Wilson CIs) by age band and BMI band from CDC BRFSS 2015 development rows, plus Pima/Early Stage distributions. No risk or prevalence claims | The CDC file has no survey weights; test sets stay untouched | Alice | Pending |
| 33 | 2026-12-03 | **WP9 W2:** COVID-19 enters as descriptive analytics plus a forecasting-feasibility study on WHO weekly reported cases (CC BY 4.0, required citation), Greece plus comparison countries, fixed time window | Official aggregate data; no individual records | Alice | Pending |
| 34 | 2026-12-03 | **WP9 W3:** forecasts evaluated only by rolling-origin CV against naive baselines (MAE, MASE); "no better than naive" is a reportable result | Time-series validity | Alice | Pending |
| 35 | 2026-12-03 | **WP9 W4:** download one WHO COVID-19 CSV when 3b starts, checksummed and registered; no other COVID download | Data governance | Alice | Pending |
| 36 | 2026-12-03 | **WP9 W5:** COVID-19 individual-level classification deferred with written justification (data access, privacy, label bias, time); Mexican DGE open data named as the route if the supervisor requires it | Scope change needs the supervisor (Gate 4) | Alice | Pending |
| 37 | 2026-12-03 | **WP9 W6:** forecasting with numpy/pandas/scikit-learn; `statsmodels` only with a recorded decision | Minimal dependencies | Alice | Pending |
| 38 | 2026-12-03 | **WP9 W7:** optional app page with only the aggregate W1/W2 charts and the disclaimer; nothing user-specific | Anonymous analytics | Alice | Pending |
| 39 | 2026-12-03 | **WP3 explanations:** SHAP-style values for the D5 CV-selected model and logreg per dataset, on development rows only; interventional Shapley values by antithetic permutation sampling (16 permutations, 100 background rows, up to 1000 explained rows, seed 20261203) implemented with numpy instead of adding `shap`; margin scale; aggregates only; stability across a second seed reported | No change to pinned dependencies; test rows stay spent-but-untouched; per-row values could rebuild records | Alice | Pending |
| 40 | 2026-12-03 | **WP4:** the app's diabetes demo runs the D5 Pima logistic regression (refit on development rows), exported as JSON parameters (no pickle), via new `POST /api/v1/diabetes/d5/predict` and in-browser for the static site; Experiment 0 stays on `/api/v1/diabetes/predict`. A results section shows D5 results for all three datasets from committed records | Formal model in the app; same 8-field form; JSON cannot execute code; static demo keeps working. Alternatives (keep Experiment 0; CDC hist_gb with a 21-question form) declined | Alice (chose option) | Pending |
