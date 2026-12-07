# Work Log (append-only)

Record only what actually happened. Never fabricate entries.

## 2026-11-30 — Phase 0 reconnaissance + M0a (green main, safe inference)

**Branch:** `fix/backend-ml-deps` (from `main` @ `99ed003`, after `git pull --ff-only`; local main was 6 commits behind).

**Reconnaissance findings (observed):**
- CI on `main` failing since PR #10 (run 46397793838): backend `ModuleNotFoundError: joblib` at conftest import; `backend/requirements.txt` lacked ML dependencies. Frontend job passed.
- Missing model artifact produced an unhandled HTTP 500.
- `machine-learning/diabetes/training/train_pima.py` line 3 `import probability` fails (`ModuleNotFoundError`); unused and shadowed at line 103. An unrelated PyPI package named `probability` exists — do not install it.
- Zero-to-missing preprocessing lives outside the serialized pipeline (training and inference copies currently match).
- README/module catalogue still describe diabetes as unimplemented.

**M0a changes:**
- `backend/requirements.txt`: added scikit-learn (`>=1.9,<1.10`, PROVISIONAL pending Experiment 0 training version), numpy, pandas, joblib.
- `backend/app/core/config.py`: `diabetes_model_path` setting (`ALIK_DIABETES_MODEL_PATH`), default unchanged (`backend/models/diabetes_model.joblib`).
- `backend/app/services/diabetes_model.py`: `ModelUnavailableError` for missing/unloadable artifacts; path-keyed cache; extracted `to_feature_frame`. Prediction logic unchanged.
- `backend/app/api/v1/endpoints/diabetes.py`: 503 when model unavailable; `response_model`.
- `backend/app/schemas/diabetes.py`: `DiabetesPrediction` (same keys as before).
- `backend/.env.example`: documented the model path variable.
- `backend/tests/test_diabetes.py`: 12 tests using a synthetic in-temp-dir model.

**Commands and results:**
- Clean venv (Python 3.14.10) from `requirements-dev.txt` only → `python -m pytest -q`: **21 passed**, 1 warning (Starlette httpx deprecation, pre-existing).
- Wheels for the pinned ML deps confirmed available for Python 3.12 (CI) and 3.14.
- Frontend checks: **not run** (no frontend files changed).
- CI on this branch: **not run** (not pushed).

**No** datasets downloaded, models trained on real data, commits or pushes made.

**Blockers / open questions:**
- Which scikit-learn version trained the existing local `diabetes_model.joblib`? Adjust the pin to match.
- Did the historical 70.78% run use the committed `train_pima.py` or a local variant without `import probability`? Needed for M0b.

**Next milestone:** M0b — preserve Experiment 0 (historical record doc, runnable training script with CLI paths, stale-doc corrections).

## 2026-11-30 — M0a pushed; PR #11 CI result

**Branch:** `fix/backend-ml-deps` — commits `712d8b1` (instruction pack) and `3002709` (backend fix), pushed to origin.

**PR:** https://github.com/alikiklimi/healthcare-ai-thesis/pull/11 (open, not merged).

**CI (run 46461484103, on `3002709`):**
- Backend (pytest): **pass** (34s) — previously failing on `main` since PR #10.
- Frontend (lint, typecheck, test, build): **pass** (15s).

This supersedes the "CI on this branch: not run" note in the entry above.

**Still open:** scikit-learn version that trained the local Experiment 0 artifact; which script variant produced the historical 70.78% result (needed for M0b).

## 2026-11-30 — Dataset provenance (PR #12) + Experiment 0 verification

**Branch:** `docs/dataset-provenance`. **PR:** https://github.com/alikiklimi/healthcare-ai-thesis/pull/12

**Datasets:** organised into git-ignored `data/raw/{pima,cdc,early_stage,_downloads}`; checksums in `data/raw/SHA256SUMS`; sources and label mappings recorded in `DATASET_REGISTRY.md`.

**Original training project inspected** (user-supplied zip `diabetesML 2.zip`, now stored outside the repo; only 5 small files extracted to a scratch directory; the bundled `.venv` was never executed):
- `main.py` is byte-identical to committed `train_pima.py` (`e2f368a`), including `import probability`.
- The training venv contained the unrelated PyPI package `probability 0.0.163`, which is why the import succeeded. The name is unused (shadowed at line 103).
- Training venv: Python 3.15.2 (macOS), scikit-learn 1.9.1, numpy 2.5.5, pandas 3.1.1, joblib 1.6.0.
- Training CSV is byte-identical to `data/raw/pima/pima-indians-diabetes.csv` (sha256 `c1e0f7d5…f238`).
- `diabetes_model.joblib` (sha256 `69dcd9d6…099d`, saved 2026-11-28): static scan with pickletools/raw bytes before loading showed only sklearn/numpy/joblib classes and `builtins.slice`; records `_sklearn_version` 1.9.1.
- `pima-indians-diabetes-database.ipynb` is a Kaggle-environment notebook (`/kaggle/working`, different headered CSV, LDA/PCA+LR/XGBoost CV scores 0.773/0.779/0.75). Its outputs could not have been produced by this venv (no xgboost; `KFold(random_state=…)` without shuffle errors in current sklearn). **Not Experiment 0; likely third-party; must not be reported as Alice's results without attribution.**

**Experiment 0 reproduction check (verification only, not a new result):**
- Command: committed `train_pima.py` with only line 3 (`import probability`) removed, run in a scratch dir on the verified CSV; Python 3.14.10, scikit-learn 1.9.1, numpy 2.5.5, pandas 3.1.1, joblib 1.6.0.
- Output: accuracy 0.7077922 (109/154); confusion matrix `[[82, 18], [27, 27]]`; class 1 precision 0.60, recall 0.50, F1 0.55 — **identical to the historical figures.**
- Comparison with the original artifact: coef_ max |diff| 1.7e-16, intercept diff 0, imputer medians and scaler means identical, predict_proba max |diff| on all 768 rows 4.4e-16, n_iter_ 8 vs 8; no InconsistentVersionWarning. Joblib bytes differ (platform/Python version), fitted model is numerically equivalent.
- The reproduced artifact was not kept in the repo.

**Next:** M0b (record Experiment 0 formally, make the script runnable with CLI paths, `*.zip` in `.gitignore`), then the benchmark harness for the training matrix.

## 2026-11-30 — M0b + benchmark harness; first development-CV results

**Branch:** `chore/m0b-experiment0` → `feat/diabetes-benchmark` (stacked; not pushed yet).

**M0b (`f9fdbe6`):** Experiment 0 script made runnable (CLI paths, explicit schema checks, unused import removed); refactor verified to produce a byte-identical model (sha256 `d9b8d4d5…`) and the historical metrics. Added `EXPERIMENT_000_PIMA_POC.md`, `DECISIONS.md`, ML CI job, `*.zip` ignore; corrected stale docs.

**Harness (`c7ba764`, `b2b729a`, `365a314`):** `machine-learning/diabetes/src/diabetes_ml`. 40 synthetic-data tests pass. Bug found before the CDC run: CDC header has the target first; fixed with explicit `file_columns` (`365a314`).

**Data profiling (counts only):** Early Stage 269/520 exact duplicate rows (251 unique) → group-aware splits; CDC 24,206 duplicate rows, 1,566 duplicate feature patterns with conflicting labels → treated as distinct respondents (not grouped); Pima no duplicates.

**Runs (development CV only; final test rows frozen in `results/<dataset>/split_seed20261130.json`, never scored):**
- `pima-20261130T171320Z` and `early_stage-20261130T171420Z`, code `b2b729a`, clean tree, Python 3.14.10, scikit-learn 1.9.1, `--n-jobs 12`; ~60 s and ~50 s wall time.
- An earlier identical run was discarded because the tree was dirty (uncommitted `DECISIONS.md`); the clean rerun produced identical numbers.
- Pima PR-AUC (mean ± SD, 15 outer folds): logreg 0.732 ± 0.068, svm 0.723 ± 0.069, random_forest 0.709 ± 0.060, hist_gb 0.695 ± 0.048, mlp 0.678 ± 0.091, tree 0.665 ± 0.049, dummy 0.349.
- Early Stage PR-AUC: svm 0.990 ± 0.010, random_forest 0.986 ± 0.015, hist_gb 0.983 ± 0.018, logreg 0.977 ± 0.016, mlp 0.926 ± 0.071, tree 0.915 ± 0.068, dummy 0.615.
- Status: PROVISIONAL (protocol not approved). Not final results.

**CDC timing probe (no results produced):** single 1-core fits on 81,177 dev rows: random_forest 8.2 s (125 MB model), mlp 4.7 s, others < 0.5 s; peak RSS 0.57 GB. Estimated full CDC run 10–20 min at `--n-jobs 12`.

**Next:** CDC run; then D1 decisions (CDC target, selection metric) and D4 (threshold tuning, calibration).

## 2026-11-30 — CDC development-CV benchmark (matrix complete for development CV)

- Run `cdc_binary-20261130T171952Z`, code `96d8ba8` (clean), Python 3.14.10, scikit-learn 1.9.1, `--n-jobs 12`, wall time 1,068 s (17.8 min). Final test rows (50,736) frozen in `results/cdc_binary/split_seed20261130.json`, never scored.
- Development rows 202,944, prevalence 0.139. Outer 5-fold × 1, inner 2-fold, not grouped (decision #8, proposed).
- PR-AUC (mean ± SD, 5 folds): hist_gb 0.432 ± 0.004, random_forest 0.429 ± 0.004, mlp 0.427 ± 0.003, logreg 0.404 ± 0.004, svm (linear) 0.404 ± 0.004, tree 0.402 ± 0.004, dummy 0.139. ROC-AUC 0.817–0.830 for all learned models.
- At default thresholds, recall is low (0.07–0.15) for logreg/svm/rf/mlp. For tree and hist_gb the inner search chose `class_weight` differently across folds (PR-AUC is threshold-independent), so their threshold-based metrics vary widely (recall SD ≈ 0.35). Threshold-based CDC metrics are therefore not interpretable until threshold selection (D4) is added.
- Status: PROVISIONAL. All 21 matrix cells (3 datasets × 7 models) now have development-CV results.

## 2026-11-30 — D4: threshold selection + calibration assessment (development CV)

**Branch:** `feat/d4-thresholds`. Code `24da767` (clean). Runs: `pima-20261130T174204Z` (80 s), `early_stage-20261130T174324Z` (64 s), `cdc_binary-20261130T174522Z` (1,545 s). Same frozen splits; final test rows never scored. Ranking metrics (PR-AUC/ROC-AUC) identical to the previous runs, confirming determinism. Earlier result files are kept as history and are superseded by these.

**Findings (PROVISIONAL):**
- `recall_0.80` policy (threshold from training-row OOF scores) delivered validation recall close to target: CDC 0.80 ± 0.01–0.02 for every learned model, Pima 0.81–0.83, Early Stage 0.76–0.84.
- CDC at recall ≈ 0.80: specificity 0.68–0.70 for all learned models — practically equivalent. The fold-to-fold instability of tree/hist_gb at the default threshold (recall SD ≈ 0.35) disappears (SD 0.01–0.02), because the threshold now compensates for the `class_weight` choice.
- Pima at recall ≈ 0.81: specificity 0.65 (mlp) to 0.75 (random_forest). Early Stage at recall ≈ 0.80: specificity 0.95–0.98 for logreg/rf/hist_gb/svm.
- `max_f1` policy: CDC F1 0.46–0.47 for all learned models (recall ≈ 0.61, specificity ≈ 0.83); Pima F1 0.65–0.71; Early Stage 0.85–0.95.
- Calibration (ECE, uncalibrated probabilities): CDC logreg 0.013, random_forest 0.010, mlp 0.006 (well calibrated on these folds); CDC tree 0.101 and hist_gb 0.098 (both often selected `class_weight="balanced"`, which inflates probabilities). Pima 0.087–0.146 and Early Stage 0.093–0.194; with ~120 and ~80 validation rows per fold, binned ECE is noisy and biased upward, so these are weak evidence.

**Interpretation for D4b (recalibration):** thresholds are chosen on the model's own score scale, so recalibration would not change the threshold-based results. It matters only if scores are shown as probabilities. Proposed: no recalibration for the benchmark; keep calling app outputs "model scores", not risk.

## 2026-12-01 — D5 preparation: bootstrap confidence intervals (no data evaluated)

**Branch:** `feat/bootstrap-ci`. New module `machine-learning/diabetes/src/diabetes_ml/bootstrap.py` and `tests/test_bootstrap.py` (13 tests, synthetic data only). Not wired into the benchmark CLI and not run on any real data; the one-time test evaluation (D5) still needs protocol sign-off (`DECISION_MEMO_D1.md`).

- Percentile bootstrap, default 2000 resamples, 95% intervals, fixed seed `20261201`. Point estimate = metric on the full evaluation set.
- Cluster resampling when groups are given (whole groups drawn with replacement), so Early Stage duplicate rows move together, as required by protocol item 9; otherwise ordinary row resampling.
- Resamples are represented as row weights, so `paired_difference` scores two models on the same resamples (interval for metric A − metric B). An interval containing 0 means "not distinguished by this test set", not "equivalent".
- Resamples where a metric is undefined (no positives, no predicted positives) are counted in `n_undefined`; no interval is reported if fewer than 95% of resamples are valid.
- Weighted ROC-AUC/average precision computed with NumPy from precomputed score ranks; tests check equality with scikit-learn (`roc_auc_score`, `average_precision_score`, `brier_score_loss`) including tied scores and float weights, and nominal coverage in a small simulation (100 trials).
- Speed: ~1.3 s per 200 resamples at 50k rows (≈ 13 s per model for 2000 at CDC test size). An initial version calling scikit-learn per resample made the test file take 131 s; now 3.2 s.
- Full ML suite: 61 passed.

**Next:** after sign-off, D5: refit on development rows with the CV-selected configuration, score each test set once, and report these intervals.

## 2026-12-01 — Frontend: diabetes demo fixes

**Branch:** `fix/frontend-diabetes-demo`. Fixes the three frontend issues found in the Phase 0 audit; no backend or API contract change.

- `DiabetesDemo` now calls the shared API client (`api.predictDiabetes`), so it honours `VITE_API_BASE_URL` via `apiUrl` and gets `ApiError` handling (unreachable backend, 503 model-unavailable `detail`, 422 range errors).
- Inputs are kept as text; an empty field is now a "Required" error instead of being sent as `0` (`Number('')`). Client-side ranges and integer checks mirror `backend/app/schemas/diabetes.py` (the backend still re-validates). Invalid forms cannot be submitted.
- Output wording: the score is shown as a 0–1 "uncalibrated model score, not a probability or a risk estimate" instead of a percentage; titles no longer say "AI Prediction". Labels carry units.
- Tests: new `DiabetesDemo.test.tsx` (5) and 3 new `api.test.ts` cases. `npm run lint` clean, `typecheck` clean, `npm test` 16 passed, `npm run build` OK.

## 2026-12-01 — Dermatology dataset survey (no downloads)

- New `docs/claude/DERMATOLOGY_DATASET_SURVEY.md`: candidates compared on modality, size, labels, grouping IDs and licence; facts marked VERIFIED vs TO_VERIFY. Nothing downloaded.
- Verified on official sources: HAM10000 terms = CC BY-NC 4.0 and file list (≈2.8 GB images + metadata + ISIC 2018 Task 3 test images and ground truth), via the Dataverse API; PAD-UFES-20 = CC BY 4.0 (Mendeley) with class counts from the paper's Table 2; ISIC 2019/2020 sizes and CC BY-NC from the ISIC challenge page.
- Local compute observed: 16 cores, 15 GB RAM, AMD RX 6700-class GPU (gfx1031, no CUDA; ROCm support unofficial).
- Recommendation (proposal): HAM10000 with lesion-aware splits for development, ISIC 2018 Task 3 test as one-time hold-out, 7-class primary task plus predeclared binary view, PyTorch + torchvision; PAD-UFES-20 only as an optional domain-shift study.

**Next:** decisions S1–S7 with Alice/supervisor; then, with explicit approval, download HAM10000 and run the data audit.

## 2026-12-01 — Decisions recorded

- Alice approved all recommendations in the D1 memo and the dermatology survey; recorded as `DECISIONS.md` #14–#28 with **supervisor sign-off pending**. Left open: #18 MLP-vs-"deep learning" (A/B) and the `akiec` treatment in #23.
- Nothing run, nothing downloaded. D5 (one-time test evaluation) and the HAM10000 download each still need an explicit go-ahead.

## 2026-12-01 — HAM10000 download and data audit

**Branch:** `data/ham10000-audit`. Downloaded with approval from the official Dataverse record (5 files, about 3.2 GB; MD5 matched Dataverse). Extracted safely into git-ignored `data/raw/ham10000/` (3.0 GB). SHA-256 values added to `data/raw/SHA256SUMS`, and registry records added for `ham10000` and `isic2018_task3_test`.

- Integrity is clean: 10,015 development images with full metadata and 1,511 test images, all 600×450 RGB, none corrupt. One test label (`ISIC_0035068`) has no image in the archive, so evaluation uses 1,511 images.
- 7,470 lesions; `nv` is 67% of images; label source varies by class (much of `nv` comes from follow-up).
- Duplicates:
  - Exact: 2 pairs, both within a lesion; none between test and development.
  - Near-duplicates: the first 8×8 dHash attempt gave mostly false positives and was discarded. The replacement correlation method was calibrated on known same-lesion and different-lesion pairs.
  - At ≥ 0.98 correlation: one cross-lesion development pair (likely the same lesion under two ids, which will be merged for splitting), and no test image with a near-identical copy in development.
  - Limitation: the same lesion photographed differently cannot be detected this way, so the hold-out is described as a "same-source external test set".
- Audit scripts are now in `machine-learning/dermatology/scripts/` and pinned in `requirements.txt` (Pillow 13.0.0, NumPy 2.5.5). No tests for them yet (one-off audit tools). Audit write-up: `docs/claude/DERMATOLOGY_DATA_AUDIT.md`.

**Next:** freeze the lesion-aware split, then probe compute (CPU and ROCm) and add the PyTorch dependency per #26.

## 2026-12-01 — Dermatology: frozen lesion-aware split

**Branch:** `feat/derm-split`. New package `machine-learning/dermatology/src/derm_ml/` (`data.py`, `splits.py`), 9 synthetic tests, CI job `ml-dermatology`, pins (`scikit-learn==1.9.1`, `pandas==3.1.1`, `numpy==2.5.5`, `pillow==13.0.0`).

- Split per decision #24: `StratifiedGroupKFold`, 5 folds, stratified by `dx`, grouped by `lesion_id` with `HAM_0004919` merged into `HAM_0000140` (audit finding), seed `20261201`.
- Frozen at `machine-learning/dermatology/results/ham10000/split_seed20261201.json`. It holds public image ids and folds only, no patient fields. Fingerprint `7e875e1f5343217f…`, metadata sha256 verified. A second run verified the file instead of rewriting it.
- 10,015 images in 7,469 groups; each fold has 2,003 images and 1,493–1,495 lesions; the largest class-share deviation per fold is 0.0004. Each fold has 23 `df` and 28–29 `vasc` images.
- The ISIC 2018 Task 3 test set is not read by any of this code.

**Next:** compute probe. Install PyTorch (CPU and ROCm builds), time one epoch at 224 px, and decide the training budget.

## 2026-12-01 — Static GitHub Pages demo (in-browser Experiment 0)

**Branch:** `feat/pages-static-demo` (from `main` @ `d44cfc3`). Requested by the technical collaborator to showcase the prototype on the go. Needs Alice's review: this adds a second inference path (browser) alongside the unchanged FastAPI one.

**Changes:**
- `machine-learning/diabetes/training/export_pima_browser.py`: flattens the trusted local Experiment 0 artifact into per-feature JSON (median, mean, scale, coef + intercept). Output is git-ignored (model weights).
- `frontend/src/lib/pimaModel.ts`: TypeScript evaluation (zero→missing, median imputation, scaling, logistic; class = decision > 0 as in scikit-learn).
- `frontend/src/lib/api.ts`: `VITE_DEMO_MODE=static` → predictions computed in the browser, module catalogue from a build-time `/api/v1/info` snapshot. Default (API) mode unchanged.
- `StatusPill`/`App`: "Static demo" label; no "start the backend" hint in static mode.
- `vite.config.ts`: `BASE_PATH`; dev-proxy keys anchored (`'/health'` was a prefix match that captured `/healthcare-ai-thesis/`).
- `.github/workflows/pages.yml`: build + deploy; parameters from secret `PIMA_MODEL_JSON`.

**Verification (local):**
- Parity, real Pima data (768 rows, not a new result): max |score diff| TS vs scikit-learn 2.2e-16; 0 class mismatches. Parity file kept outside the repo.
- Frontend: lint clean, typecheck clean, 24 tests passed, build OK. Static build served under `/healthcare-ai-thesis/`: page, JS, model JSON, info snapshot all HTTP 200.
- Dev proxy after anchoring: `/health`, `/api/v1/info`, `/api/v1/diabetes/predict` all 200 (score 0.2093 for the sample input, unchanged).
- ML: 65 passed (4 new, synthetic data). Backend: 21 passed.
- Workflow not yet run on GitHub (Pages not enabled; needs admin).

**Open:** Alice to approve the browser inference path, enable Pages, add the secret. Repo is private: Pages requires a paid plan or a public repo, and the published site is public either way. Dataset licence review (registry) still pending; the published parameters are derived from Pima.

## 2026-12-01 — Dermatology compute probe

**Branch:** `feat/derm-compute-probe`.

- Disk: the btrfs `/home` was fully allocated (1 MiB unallocated, metadata full), so `pip install` failed with ENOSPC even though `df` showed 14 GB free. The partial venv was removed. Alice ran `btrfs balance -dusage=25/50`, which left 22 GiB unallocated.
- Installed the CPU builds of torch 2.15.0 and torchvision 0.29.2 in the git-ignored `machine-learning/dermatology/.venv` (1.4 GB), pinned in `requirements-train.txt`. CI does not install them.
- `scripts/compute_probe.py` uses random weights, downloads nothing, reads development images only and computes no metrics. Results are in `results/compute_probe.json` (Ryzen 7 3700X, 8 torch threads, no CUDA/ROCm):
  - Image pipeline: 141 images/s with 0 workers, 725 with 4, 1,102 with 8.
  - Training at 224 px, batch 32: small CNN 25.4 images/s, ResNet-18 21.3, EfficientNet-B0 13.2. That is ≈ 5.3, 6.3 and 10.1 min per epoch for 8,012 training images per fold.
  - Inference only (frozen features): about 70 images/s for ResNet-18.
- Alice approved the training budget as decision #29 (supervisor pending): select settings on fold 0, then 5-fold CV for the small CNN, ResNet-18 fine-tuning and frozen features, with EfficientNet-B0 optional. About 20–25 CPU hours.

**Next:** training code (dataset and transforms, models, train loop with early stopping, per-fold metrics). It will download the pretrained ResNet-18 weights from torchvision's official source with a hash check.

## 2026-12-02 — Dermatology training code

**Branch:** `feat/derm-training`. New modules `derm_ml/models.py`, `metrics.py`, `train.py`, the fold-0 grid script `scripts/run_fold0_selection.sh`, and 11 new tests on synthetic images (20 tests in total). CI now installs CPU torch for the dermatology job. `machine-learning/dermatology/runs/` is git-ignored.

- Models: `small_cnn` (from scratch), `resnet18` (fine-tuned), `resnet18_frozen` (linear head only, BatchNorm in eval mode). Pretrained weights come from `https://download.pytorch.org/models/resnet18-f37072fd.pth` with `check_hash=True` and `weights_only=True`. Downloaded once (46.8 MB) to `~/.cache/torch`; full SHA-256 `f37072fd47e89c5e827621c5baffa7500819f7896bbacec160b1a16c560e07ec`, which matches the file-name prefix.
- Training: inverse-frequency class weights from the training fold only, AdamW, a cosine schedule, and early stopping on validation balanced accuracy (the predeclared selection metric). Records include validation predictions per image id and full provenance. A refit mode (`--fold all`) trains on all development images.
- Smoke run on real development data (ResNet-18, 1 epoch, 256 train / 128 validation images, output in the scratchpad and not kept) ran end to end. Its numbers are meaningless and not reported.
- Fixed during the smoke run:
  - The split path was derived from `--results`. It is now always the one frozen split file.
  - The provenance dirty check ignored untracked files, so new uncommitted code reported `dirty: False`. Untracked files under the package's `src/` and `scripts/` now count. The diabetes harness has the same blind spot; its code was fully committed when its results were produced, so those records are unaffected.

**Next:** commit, then launch `run_fold0_selection.sh` on the clean commit (6 runs, about 7 h CPU, `nice 10`).

## 2026-12-02 — Dermatology fold-0 grid

**Branch:** `feat/derm-fold0-grid`. Six fold-0 run records (JSON, no weights) and the summary `machine-learning/dermatology/results/ham10000/fold0_selection.md`.

- All runs came from clean commit `52fa08a` and validated on all 2,003 fold-0 images. The hold-out was not used.
- Best validation balanced accuracy per model: resnet18 lr 3e-4 0.780, small_cnn lr 3e-4 0.606, resnet18_frozen lr 3e-3 0.576. These are for selection only, not results.
- Measured epoch times: 6.4 min (resnet18), 10.8 min (small_cnn, slower than the probe's 5.3 min because of its double-convolution blocks), and 2.5 min (frozen).
- Interruptions:
  - 01:10 UTC: the PC froze (suspend/resume plus errors on an unrelated HDD).
  - 09:24 UTC: the assistant's tooling stopped a relaunched run.
  - Both small_cnn runs were rerun from scratch. No partial run was kept.

**Proposed for the 5-fold CV (needs approval):** resnet18 lr 3e-4, max 15 epochs, patience 3; small_cnn lr 3e-4, max 20, patience 4; resnet18_frozen lr 3e-3, max 10, patience 3. About 28 h CPU in the worst case. Limitation: fold 0 is reused in the CV.

## 2026-12-02 — D5 code: one-time diabetes test evaluation (no test row scored yet)

**Branch:** `feat/diabetes-d5`. Worked on in a separate git worktree, so the running dermatology CV (main worktree) keeps clean provenance.

- Alice closed #18 with option A: the scikit-learn MLP is the tabular neural network, and the dermatology CNNs carry the title's "deep learning". She also gave the D5 go-ahead (decisions #30, #31; supervisor sign-off pending).
- New `diabetes_ml/final_eval.py`. Its docstring is the pre-registered protocol:
  - Development rows only: grid search with inner CV (same as nested CV) → refit → `max_f1` and `recall_0.80` thresholds from out-of-fold scores.
  - Then the test rows are scored once per model: default rule plus both policies, 95% percentile bootstrap (2000 resamples, cluster over duplicate groups), test ECE.
  - Paired comparisons: each learned model minus logreg, on PR-AUC and ROC-AUC.
  - The CV-selected model comes from the pinned CV records of 2026-11-30.
  - Per-row test scores are saved (`final_test_scores_seed20261130.csv.gz`), so later analyses never need to rescore the test set.
- Safeguards:
  - Refuses to run on uncommitted code (untracked package code counts).
  - Refuses a missing or mismatching frozen split (it never creates one) and a mismatching checksum.
  - Refuses if a final record already exists.
- 8 new tests on synthetic data, including:
  - test rows never reach fitting;
  - all fitting happens before any scoring;
  - write-once;
  - dirty code is refused;
  - the default threshold matches `predict`;
  - cluster bootstrap for grouped data.
- Full diabetes suite: 73 passed.
- Environment: the diabetes pins (scikit-learn 1.9.1, numpy 2.5.5, pandas 3.1.1, joblib 1.6.0) are identical in the dermatology venv, which is reused.

**Next:** merge, then run `final_eval --dataset all` once from the merged commit (low priority, 2–3 jobs, alongside the dermatology CV), then a results PR.

## 2026-12-03 — WP9 survey: COVID-19, anonymous analytics and forecasting

**Branch:** `feat/wp9-survey` (separate worktree, while the dermatology CV and D5 run in the background). New `docs/claude/COVID_ANALYTICS_SURVEY.md`. Desk research only: nothing downloaded or analysed.

- Verified on the publishers' pages:
  - WHO COVID-19 dashboard data: CC BY 4.0 with a required citation; weekly reporting since August 2023.
  - Our World in Data: CC BY 4.0; GitHub repository archived on 24 March 2026, with its last update there on 19 August 2024.
  - iMEdD Lab: CC BY-NC; no age data.
- Not verifiable (pages returned 403/404): the Mexican DGE open data and the Israeli tested-individuals data. Both are marked TO_VERIFY.
- Verified locally: the CDC BRFSS 2015 file has no survey weights, so only unweighted sample proportions are possible.
- Alice approved W1–W7 (decisions #32–#38; supervisor pending):
  - age/BMI sample statistics from development rows;
  - WHO weekly cases for descriptive analytics and forecasting with rolling-origin CV against naive baselines;
  - a single checksummed WHO download;
  - individual-level COVID classification deferred with justification;
  - minimal dependencies;
  - an optional aggregate-only app page.

**Next:** W1 age/BMI statistics (no download needed), then W2/W3 after the WHO download.

## 2026-12-03 — W1: descriptive age/BMI statistics (development rows)

**Branch:** `feat/wp9-age-bmi`. New `diabetes_ml/descriptive.py` and `tests/test_descriptive.py` (7 tests, synthetic data), README section, and records `results/<dataset>/descriptive_dev_seed20261130.{json,md}`.

- Development rows only: the frozen split is verified and never created, and test rows are excluded even from description.
- Method: unweighted sample proportions with 95% Wilson intervals. Bands with fewer than 10 rows are suppressed, and no minimum or maximum values are reported. Each summary carries a note on its sample.
- CDC coding verified in CDC's "Calculated Variables in the 2015 Data File of the BRFSS": `Age` = `_AGEG5YR` codes 1–13 (18–24, then 5-year bands to 80+; code 14, missing, is absent from the file), and BMI bands = `_BMI5CAT` cut-offs 18.5/25/30. The file stores BMI as whole numbers, so band edges are approximate.
- Main sample shares (development rows; not prevalence):
  - CDC: 13.9% overall, rising from 1.4% (18–24) to 21.9% (70–74); 5.7% at BMI 18.5–<25 vs 23.5% at ≥ 30.
  - Pima: 34.9% overall.
  - Early Stage: 61.5% overall, reflecting how the sample was collected.
- **Bug fixed** in `final_eval.git_state` (merged in PR #26): the untracked-code check pointed at a non-existent path (`diabetes/diabetes/src`), so new untracked package code was not flagged. Edits to tracked files were always detected. D5 is unaffected: its worktree contained only committed code (verified, nothing untracked outside `results/`). A regression test now uses a real temporary git repository.
- Full diabetes suite: 81 passed.

## 2026-12-03 — D5 results: one-time diabetes test evaluation

**Branch:** `feat/diabetes-d5-results`. Records `machine-learning/diabetes/results/<dataset>/final_test_seed20261130.{json,md}` and the per-row test scores `final_test_scores_seed20261130.csv.gz` (CDC 1.3 MB).

- Run once, on 2026-12-02 21:48–22:15 UTC, from the merged commit `8cef615` (clean; frozen splits and checksums verified), with `PYTHONPATH=src python -m diabetes_ml.final_eval --dataset all --n-jobs 3` at `nice 10`, alongside the dermatology CV. It finished before the 22:24 UTC reboot.
- **CDC (primary; 50,736 test rows, prevalence 0.139):**
  - PR-AUC: hist_gb 0.433 [0.421, 0.445] (the CV-selected model; CV estimate 0.432), MLP 0.430, random forest 0.430, logreg 0.406, dummy 0.139.
  - Paired vs logreg: hist_gb +0.027 [0.021, 0.032], MLP +0.025, random forest +0.024; SVM ≈ 0; tree −0.007. The test confirms the CV ranking; there is no sign of selection overfitting.
  - `recall_0.80` policy: recall ≈ 0.80, specificity ≈ 0.70, precision ≈ 0.30.
- **Early Stage (104 rows):** PR-AUC 0.95–0.99 for all learned models. No model is distinguished from logreg (all paired intervals contain 0). The `recall_0.80` thresholds reached only 0.61–0.75 recall on test, so development thresholds did not transfer to this small sample; to be discussed as a limitation.
- **Pima (154 rows; non-confirmatory, #20):** random forest 0.743, MLP 0.706, logreg 0.672, with wide intervals.
- MLP (#30): among the best on CDC, weakest on Early Stage.
- The test set is now spent: any further evaluation on these rows must be labelled exploratory.
- Display fix only: the summaries showed the default rule as its float equivalent (e.g. SVM `4.941e-324`). They now read `> 0.5 (predict)` / `> 0 (predict)`. The `.md` files were regenerated from the stored JSON; nothing was rescored (exactly 7 rows per file changed). New test; diabetes suite 82 passed.
- The 2026-12-03 00:24 EET reboot (orderly, systemd) stopped the dermatology CV during resnet18_frozen fold 4, epoch 2. The run was restarted from scratch at 22:27 UTC; folds 1–3 were kept.

**Next:** SHAP explanations and model cards (rest of WP3), on development data only.

## 2026-12-03 — W2/W3: WHO weekly COVID-19 analytics and forecasting package

**Branch:** `feat/wp9-covid`. New package `machine-learning/covid/` (`covid_ml`): data loader, forecasting models, runner, 7 synthetic-data tests, README. New CI job `ml-covid`. Registry record `who_covid_weekly`, and the checksum added to the git-ignored `data/raw/SHA256SUMS`.

- Data: WHO weekly file downloaded 2026-12-02T22:22Z, pinned by SHA-256. The loader refuses any other version, never fills a gap inside the window, and refuses negative corrections inside an analysed series.
- Pre-declared plan (in `run.py`, before any forecast was produced):
  - primary: GR, IT, PT, MK, 2020-03-01..2023-08-27;
  - sensitivity: GR to 2025-12-28.
- **BG → MK:** BG was planned but has a missing week of cases (2022-08-28). It was replaced by the first complete country in a fixed order of Greece's neighbours (AL, MK, TR, CY), on data completeness only.
- Deaths are described only. MK has 17 missing weeks of deaths, which are counted, not filled.
- Preview on real data (results to be regenerated from the clean commit and committed separately). Primary window:
  - **Greece:** no model is distinguishable from `naive` at any horizon. At h = 4, `lag_ridge` is slightly worse.
  - **Italy, Portugal, North Macedonia:** at h = 1, `holt_damped` and `lag_ridge` beat `naive` with intervals excluding 0. At h = 4, only Italy's `lag_ridge` does.
  - **All countries:** `drift` and `snaive` are worse than `naive`. `ses` chose alpha = 1 at every origin, so it is identical to `naive`.
- Fixes during the work:
  - `dayofweek` changed to `day_of_week` (pandas deprecation).
  - A test shift was reduced so that synthetic extrapolations stay finite.
  - Ties with `naive` are now labelled "identical to naive" instead of "0% better".

**Next:** commit code → regenerate `results/who_weekly/` from the clean commit → PR. Then WP3 SHAP explanations and model cards.

## 2026-12-03 — WP3: SHAP-style explanations of the D5 models (development rows only)

**Branch:** `feat/wp3-shap`. New `diabetes_ml/explain.py`, `tests/test_explain.py` (6 tests, synthetic data), README section, decision #39 (proposed). Records `results/<dataset>/shap_dev_seed20261130.{json,md}` to be generated from the clean commit and committed separately.

- **Models:** the D5 CV-selected model plus logreg, rebuilt with the D5-recorded hyperparameters and refit on development rows with the D5 seed:
  - CDC: `hist_gb` + `logreg`;
  - Early Stage: `svm` + `logreg`;
  - Pima: `logreg`.
- **Rows:** the frozen split is verified; test rows are never explained.
- **Method:** interventional Shapley values by antithetic permutation sampling with the whole background (100 rows), implemented with numpy, so no `shap` dependency and no pin change.
  - Exact for linear models and additive per row; both properties are tested.
  - Margin (log-odds) scale.
  - Aggregates only; per-row values are not saved.
- **Stability:** a second permutation seed and background give rank correlations of 0.93–1.00, with the same top 5 in every case.
- **Preview (development rows; descriptions of the models, not causes):**
  - CDC: both models rely most on GenHlth, Age, BMI, HighBP and HighChol. The direction of ordinal CDC codes other than Age is TO_VERIFY against the BRFSS codebook.
  - Early Stage: Polyuria, Polydipsia, Gender and Itching lead; logreg also gives weight to partial paresis and Irritability.
  - Pima (Experiment 0 caveat): Glucose, BMI, Pregnancies.
- **Runtime:** about 6.5 minutes in total at `nice 15`, alongside the dermatology CV (CDC 294 s).
- The diabetes README's "Not done yet" list was stale; it now says D5 has run and only model cards remain.

**Next:** model cards (rest of WP3).

## 2026-12-03 — WP3: model cards for the D5 diabetes models

**Branch:** `feat/wp3-model-cards`. New `diabetes_ml/model_card.py`, `tests/test_model_card.py` (4 tests, synthetic records), README section. Cards `results/<dataset>/model_card_seed20261130.md`, to be generated from the clean commit and committed separately.

- **One card per dataset** for the CV-selected model (CDC `hist_gb`, Early Stage `svm`, Pima `logreg`), with logreg as comparison. The structure follows Mitchell et al. (2019), doi:10.1145/3287560.3287596.
- **Sections:** model details, intended use and out-of-scope uses, data, one-time test performance with intervals and thresholds, explanations (top 5), factors and subgroups, caveats, provenance.
- **Records only:** every number is read from committed records. The generator never opens a dataset, fits a model or scores a row. It refuses missing or mismatched records.
- **Subgroup performance is stated as not evaluated.** It was not in the D5 protocol, and the test set is spent.
- **Automatic warning:** the Early Stage card notes that `recall_0.80` reached recall 0.69 on test.
- The diabetes README's "Not done yet" now lists only subgroup performance.

**Next:** WP3 complete after merge. Then the dermatology CV summary (expected tonight), the WP4 app integration, or the CDC codebook check (GenHlth, Sex, Income, Education).

## 2026-12-03 — CDC feature coding verified against the BRFSS 2015 codebook

**Branch:** `feat/cdc-codebook`. Registry section "CDC feature coding (verified 2026-12-03)", the updated coding note in `explain.py`, and its test.

- **Sources:**
  - CDC "BRFSS 2015 Codebook Report" (PDF dated 2016-08-23, SHA-256 recorded; GENHLTH, PHYSHLTH and MENTHLTH on p. 13, SEX and EDUCA on p. 22, INCOME2 on p. 26);
  - the UCI dataset 891 API metadata;
  - the value frequencies of the local file, which agree with both.
- **Codings now confirmed:**
  - Sex: 0 = female, 1 = male.
  - GenHlth: 1 = excellent … 5 = poor, so higher means worse self-rated health.
  - MentHlth and PhysHlth: 0–30 days; BRFSS "None" (88) is 0.
  - Education 1–6 and Income 1–8: higher means more.
  - Binary features: 0 = no, 1 = yes.
- **Documentation conflict recorded:** UCI says `Diabetes_binary` 1 = "prediabetes or diabetes". In the file, 1 = diabetes only, since its 35,346 positives equal `Diabetes_012` class 2.
- **What the CDC directions now mean** (hist_gb, development rows; model behaviour, not causes):
  - Worse self-rated health, older age, higher BMI, high blood pressure and high cholesterol push the score up.
  - Male sex pushes it up slightly.
  - Higher income pushes it down.
- The CDC explanation record and model card are to be regenerated from the clean commit. Only the coding note changes; the tables are deterministic.

## 2026-12-03 — WP4: diabetes app integration (D5 model in the demo, results section)

**Branch:** `feat/wp4-app-integration`. Decision #40: Alice chose the D5 Pima logistic regression for the demo, over keeping Experiment 0 or serving CDC `hist_gb`.

- **ML (`diabetes_ml/export_app.py`, 3 tests):**
  - `params` refits the D5 Pima logreg on development rows (frozen split verified, D5 hyperparameters). It exports plain JSON parameters and checks them against scikit-learn: maximum gap on the 614 development rows is 8.9e-16.
  - The outputs (`backend/models/pima_d5_logreg.json`, `frontend/public/models/pima-d5-lr.json`) are git-ignored, because they are weights.
  - `summary` writes `frontend/src/results/diabetesResults.json` (committed; aggregates only) from the committed records. A test keeps it in sync and checks that it holds no fitted parameters.
- **Backend:**
  - New `POST /api/v1/diabetes/d5/predict`, which loads the JSON parameters with strict validation; JSON cannot execute code.
  - It returns 503 if the parameters are missing or invalid, without leaking paths.
  - Same input and output schema as before. Experiment 0 on `/api/v1/diabetes/predict` is unchanged.
  - 6 new tests, including parity with a synthetic scikit-learn pipeline. Backend suite: 54 passed.
- **Frontend:**
  - The demo now calls the D5 endpoint (or scores in the browser on the static site), with the Pima caveat and a note that the score is not a probability.
  - New "Diabetes results: final test (D5)" section with one tab per dataset: test metrics with 95% intervals, difference vs logreg, decision rules, top 5 explanation features, coding note and model-card path. It states that scores are not comparable across datasets.
  - 36 tests pass; lint, typecheck and build pass.
- **Pages:** the workflow now reads the secret `PIMA_D5_MODEL_JSON`. **Manual step for the repository admin:** add that secret. Until then the static demo reports the model as unavailable.
- **Smoke test with the real parameters:** the D5 endpoint returns 200, `Pima Logistic Regression (D5)`, version `d5-20261202T214827Z`.

**Next:** optional browser check of the page; then dermatology CV summary (tonight).

## 2026-12-03 — WP9 W7: analytics page (aggregates only)

**Branch:** `feat/wp9-analytics-page`. Implements decision #38: an optional app section with aggregate W1/W2 charts only, nothing user-specific.

- **ML (`covid_ml/export_app.py`, 4 tests):** builds `frontend/src/results/analytics.json` (committed, ~48 KB) from committed records only.
  - COVID: weekly series per country from the first evaluated week (approximate, 3 significant figures), exact totals/peaks, forecast comparisons at h = 1 and h = 4.
  - Diabetes: outcome share by age/BMI band on development rows, suppressed bands kept suppressed.
  - A sync test checks the JSON against the records and the approximate peak against the exact one. Covid suite: 11 passed with `-W error`.
- **Frontend:**
  - New `AnalyticsPage` with two hand-built SVG charts: `WeeklyLineChart` (small multiples, 2px line, 10% area, peak label, crosshair and tooltip on pointer and ←/→ keys, live readout) and `ShareDotChart` (share with 95% interval per band, overall reference line, focusable rows with tooltips).
  - Tables: exact totals and deaths, forecast Δ vs naive with intervals and a verdict (better/worse only when the interval excludes 0), and a table view of the band charts.
  - Series colour token `--color-series-1` (#257de0 light, #338ced dark), checked with the dataviz palette validator against both surfaces.
  - Wording: reported cases are not infections; sample shares are not prevalence or anyone's risk; datasets are not comparable.
  - 43 tests pass (7 new); lint, typecheck and build pass.

**Next:** browser check of the page; dermatology CV summary tonight.

## 2026-12-03 — WP10: end-to-end tests and accessibility fixes

**Branch:** `feat/wp10-app-quality`. Alice chose Playwright + axe (over axe-in-jsdom only, or no new dependencies).

- **End-to-end suite** (`frontend/e2e/`, 14 tests, headless Chromium): the real React app against the real FastAPI backend, synthetic inputs only.
  - Made-up D5 parameters in `e2e/fixtures/` (not fitted to data); PNGs generated in memory.
  - Covers: diabetes scoring through the API, client validation, model-unavailable message (503 simulated at the network layer; the backend's own 503 is covered in `backend/tests`), image upload (valid and not stored, fake PNG rejected by the server, too small, too large), skip link, arrow-key tabs, keyboard chart reading.
  - axe WCAG 2.2 AA + best-practice scans in light and dark mode, both on load and with results, field errors and alerts on screen.
- **Fixes found by the suite:**
  - Added a "Skip to main content" link; `<main id="main">` takes focus.
  - Result tabs follow the ARIA tabs pattern: one tab stop, ←/→/Home/End.
  - Fixed the heading order in the results section (h2 → h3, no skipped level).
  - Dark-mode contrast failure of red error/disclaimer text (`text-red-600`) replaced with a `--color-danger` token (#b91c1c light, 6.5:1; #fca5a5 dark, 9.2:1).
  - Buttons and card borders use theme tokens instead of fixed blue/currentColor.
- **CI:** new `e2e` job (Python 3.12 backend + Node 22, Playwright Chromium headless shell); the report is uploaded on failure.
- **Checks:** unit 43 passed; e2e 14 passed; lint, typecheck and build pass.

**Limits:** automated scans catch only part of all accessibility problems; a manual screen-reader pass and a browser check remain.

## 2026-12-03 — Frontend milestone 1: English / Greek foundation

**Branch:** `feat/i18n-foundation`. Alice asked for the whole project in English and Greek. Her decisions:
- the app follows the browser's language;
- separate pages come next (milestone 2);
- I draft the Greek and she reviews it.

- **i18n core** (`frontend/src/i18n/`, no new dependency):
  - Typed dictionaries `en.ts`/`el.ts` with identical keys, enforced by TypeScript.
  - `useI18n()` gives the dictionary, language-aware formats (Greek `0,732`, `253.680`, `34,8%`, `3 Δεκ 2026`, `241 χιλ.`) and `tx` for generated bilingual text.
  - Language detection: saved choice → Greek browser → English.
  - `<html lang>` follows the language.
  - The ΕΛ/EN switch shows each language's own name, which satisfies WCAG 2.5.3 (found by axe).
- **All components translated:** App, status, modules, diabetes demo and form validation, D5 results, analytics with both charts, dermatology demo with upload validation. Field and upload errors follow a language switch.
- **Server messages:** all 18 backend messages (error details, disclaimers, placeholder text) map to Greek in `i18n/server.ts`. A unit test reads the backend source and fails on any message without a Greek version. Unknown text is shown unchanged. The API itself is unchanged.
- **Generated JSON:**
  - `diabetes_ml.export_app` and `covid_ml.export_app` write `{en, el}` for every sentence (status, titles, roles, caveats, coding notes).
  - Greek text lives in their `EL` maps, and a missing translation raises an error.
  - Tests in both packages; both JSON files regenerated.
- **Tests:**
  - unit 57 (14 new): matching dictionaries with no untranslated Greek; argument use in every function; Greek and English formats; detection; switching and persistence; "no English sentences left on the Greek page";
  - e2e 16 (2 new, browser locale `el-GR`): opens in Greek, scores through the API, axe scan in Greek, translated server error, switch to English;
  - lint, typecheck and build pass. Diabetes export tests 4 and covid suite 12 pass.
- **Review:** `docs/TRANSLATION_REVIEW.md` lists about 50 medical, statistical and forecasting terms as **draft** for Alice.

**Next:** milestone 2 (pages + navigation).

## 2026-12-03 — WP11 (part A): reproducibility audit and re-execution check

**Branch:** `feat/wp11-repro-audit`. Alice chose to re-run the small experiments now (CDC after the dermatology CV) and to add matplotlib figures in a follow-up PR.

- **Audit** (`machine-learning/reporting`, `thesis_report.audit`, records only, standard library): 19 diabetes/COVID records checked for commit in merged history, clean tree, library versions, dataset checksum listed in the registry, frozen split fingerprints, and links (CV → D5 → SHAP → model card → app summary). All pass; no cross-record problems. Earlier CV records not used by D5 are labelled superseded. Known gap: the descriptive (age/BMI) records do not store library versions. Output `docs/reproducibility/AUDIT.md`, kept in sync by a test; new CI job `reporting` (full git history).
- **Re-execution** (`thesis_report.rerun`, from clean commit `a42ffc4`, into a scratch folder only): Pima and Early Stage (frozen split, development CV, D5 including the per-row test-score file, descriptive, SHAP) and the COVID forecasting report and forecasts file. **11/11 identical**: every number equal; only run ids, timestamps, code commit and wall-clock timings differ. The D5 re-run repeated the frozen procedure for reproduction only; nothing was selected or changed. Record: `docs/reproducibility/rerun-20261203T154058Z.json`, summary `RERUN.md`.
- **Guide:** `docs/reproducibility/REPRODUCE.md` (environment, data paths and SHA-256, commands in order, outputs).
- **Remaining:** CDC re-run (~1 h) after the dermatology CV; dermatology audit/re-run after its final evaluation; tables and figures (part B).


## 2026-12-03 — Frontend milestone 2: separate pages and navigation

**Branch:** `feat/pages-navigation` (from `main` after PR #39). Alice chose separate pages with a menu and hash URLs (they work on GitHub Pages without server rewrites).

- **Router:** `src/lib/router.ts`, about 25 lines, no dependency. `#/`, `#/diabetes`, `#/dermatology`, `#/analytics`; any other `#/…` address shows a not-found page. Back/Forward and direct links work.
- **Pages** (`src/pages/`):
  - Home: intro, three page cards, backend module grid.
  - Diabetes: D5 demo and final-test results.
  - Dermatology: upload pipeline.
  - Analytics: COVID and age/BMI.
  - Not found.

  The existing components are unchanged.
- **Layout (`App.tsx`):**
  - The header has the brand link, status, language switch and the main menu (`MainNav`, `aria-current="page"`, scrolls sideways on narrow screens).
  - The non-diagnostic disclaimer sits at the top of every page.
  - The tab title follows the page and the language.
  - On a page change the view returns to the top and focus moves to the page's h1, but not on first load. The check compares the previous route, because StrictMode runs effects twice.
  - The skip link focuses `<main>` without changing the hash, since the hash is the page address.
- **Text:** new `nav` and `pages` entries in `en.ts`/`el.ts` (Greek is a draft for Alice's review).
- **Tests:**
  - unit 80 (23 new): router parsing; each page opened directly with its own h1, title, active menu item and disclaimer; menu navigation with focus; no focus move on first load under StrictMode; not-found page in both languages; skip link keeps the address; "no English left in Greek" now runs on every page;
  - e2e 30 (14 new or changed): axe WCAG 2.2 AA scan of every page in light and dark mode and in Greek; menu, Back, home cards and not-found navigation; no sideways page scroll at 360 px; existing feature tests now open their own page;
  - lint, typecheck and build pass. Screenshots checked at 1280 px (EN) and 375 px (EL).
- **API:** unchanged.

**Next:** milestone 3 (visual polish, mobile layout, self-hosted fonts).

## 2026-12-03 — Frontend milestone 3: visual polish, phone layout, self-hosted fonts

**Branch:** `feat/visual-polish` (from `main` after PR #40).

- **Fonts:**
  - Removed the Google Fonts `@import`, which sent every visitor's IP address to Google.
  - Inter and Source Serif 4 now come from `@fontsource-variable/inter@5.3.0` and `@fontsource-variable/source-serif-4@5.3.1`, pinned exactly (OFL-1.1, `npm audit`: 0 vulnerabilities). The build bundles them, Greek subsets included.
- **Phone layout:** screenshots of every page at 360 px (EL) and 1280 px (EN) found three problems:
  - The diabetes page was 499 px wide because of an unbroken model-card path. It now wraps with `break-all`.
  - Wide tables were cut off. They now sit in `TableScroll`: a named, focusable scroll box with a bilingual "scroll sideways" hint on small screens. Interval values stay on one line.
  - The menu's last item was cut off. Tighter spacing on phones makes all four items fit in Greek at 360 px.
  - Section cards use smaller padding on phones.
- **Polish:**
  - Section headings use the serif display font, like page titles.
  - Cards use the surface colour.
  - The active menu item has an accent underline, not only a background.
  - `color-scheme: light dark` (CSS and meta) and `theme-color` for both modes.
- **Tests:**
  - unit 80, all pass (one new dictionary key);
  - e2e 40 (10 new): no request leaves the site; both fonts load, Greek included; every page at 360 px in EN and EL has no page-level sideways scroll and the whole menu visible; table boxes scroll with the keyboard;
  - lint, typecheck and build pass. Screenshots re-checked, including dark mode.
- **API:** unchanged.

**Next:** milestone 4 (About & method page).

## 2026-12-03 — Frontend milestone 4: About & method page

**Branch:** `feat/about-method` (from `main` after PR #41).

- **New page `#/about`** (`src/pages/AboutPage.tsx`), in English and Greek. It is written only from repository records (decisions #3, #7–#8, #14–#17, #20, #24–#25, #31–#34, #39–#40, the dataset registry and the dermatology audit):
  - what the prototype is and is not; nothing entered or uploaded is stored (checked: the backend only logs model-loading errors);
  - datasets table: sizes from the registry and audit, use, source; never combined or compared; licences still being checked (memo D8);
  - the diabetes method in 6 steps (split first, nested CV, PR-AUC chosen in advance, thresholds from development rows, one-time D5 test, Shapley values on development rows), plus the Pima / Experiment 0 caveat;
  - dermatology and COVID/age-BMI method. No image results are shown, because the CV is still running;
  - limits, reproducibility (link to `REPRODUCE.md` on GitHub), AI-assistance disclosure, credits (fonts, the required WHO citation).

  The page contains no scores and no conclusions.
- **Menu:** fifth item "About & method". On phones the menu now wraps to a second line instead of scrolling, so all items stay visible.
- **Tests:**
  - unit 84 (4 new): router, page opened directly, About content and disclosure in both languages with locale number formats, "no English in Greek" on `#/about`;
  - e2e 45: every existing per-page check (axe light/dark/Greek, 360 px EN/EL, no outside requests) now includes `#/about`;
  - lint, typecheck and build pass. Screenshots at 360 px (EL) and 1280 px (EN).
- **For Alice:** review the Greek page text and the disclosure wording (`docs/TRANSLATION_REVIEW.md`). Author, supervisor and institution names are deliberately not on the public page; add them only if you want them there.
- **API:** unchanged.

**Next:** the four frontend milestones are complete. Remaining project work: dermatology CV results, CDC re-run, WP11 part B.

## 2026-12-03 — Frontend redesign PR 1: foundation and home page

**Branch:** `feat/redesign` (from `main` `1aac1e7`). Spec: `docs/superpowers/specs/2026-12-03-frontend-redesign-design.md` (approved by Alice). Plan: `docs/superpowers/plans/2026-12-03-redesign-pr1-foundation-home.md`.

- **Look:** new fonts (Geologica, Commissioner, Fira Code, self-hosted, Greek included), grid-paper background, colour-coded topics, hand cursor on everything clickable, visible focus rings (not on headings that receive focus after a page change).
- **Light and dark mode** with a remembered header toggle and no flash on load.
- **Motion** library (MIT): reveal on scroll, count-up numbers, highlighter headline, sliding menu indicator, page cross-fades. Reduced motion shows everything at once.
- **Header:** logo, compact `EN / ΕΛ` switch (full names for screen readers), theme toggle; the API status moved to the footer.
- **Home page:** the question "Can AI read health data?", "Try the model" / "How it works", an animated diabetes card (illustration only, no score; "Not a diagnosis"), key numbers (3 · 7 · 10,015 · 1), the non-diagnostic notice, three steps (split, compare, check), topic cards, research modules.
- **Tests:** unit 98 · e2e 53 (new: themes, no-flash, hand cursor, fonts, home actions, count-up, reduced motion, heading focus ring). axe waits for entrance animations to finish before scanning. typecheck, lint, build pass; `npm audit --omit=dev`: 0 vulnerabilities.
- **Bundle:** main JS 474.2 kB, **149.3 kB gzip** (before: 99 kB gzip; Motion and the new home components), CSS 7.8 kB gzip.
- **For Alice:** check the Greek home copy (`docs/TRANSLATION_REVIEW.md`, "Redesign (home)") and the logo.
- **API:** unchanged.

**Next:** redesign PR 2 (inner pages, "Show details" disclosures, tab and chart animations, drag-and-drop upload).

## 2026-12-03 — Frontend redesign PR 2: inner pages

**Branch:** `feat/redesign-inner` (from `main` after PR #43). Plan: `docs/superpowers/plans/2026-12-03-redesign-pr2-inner-pages.md`.

- **All inner pages:** a coloured header block (Diabetes green, Dermatology salmon, Analytics blue), cards in the PR 1 style, a sliding indicator on dataset and country choices.
- **Diabetes:** the demo score is an animated bar with its number and "not a probability"; results show a one-line summary per dataset (selected model, PR-AUC with interval, no-skill level). The full tables, decision rules and explanations are behind "Show details" and stay open across dataset tabs. The Pima / Experiment 0 caveat and "do not compare datasets" stay visible.
- **Dermatology:** large drag-and-drop area that is also the file picker; identical validation for both. The intro (no trained model yet; not a diagnosis) stays visible.
- **Analytics:** charts first, drawn in on view; totals and forecast checks behind "Show details"; the WHO citation stays visible.
- **Chart colours re-validated** (dataviz validator): `#257de0` on `#ffffff` and `#338ced` on `#211a18` — all checks PASS.
- **Tests:** unit 111 · e2e 57 (new: details by keyboard, score meter, dropped image through the API, charts drawn at once with reduced motion, charts finish drawing on scroll). typecheck, lint, build pass; `npm audit --omit=dev`: 0 vulnerabilities.
- **Bundle:** main JS 481.8 kB, **151.0 kB gzip** (PR 1: 149.3 kB).
- **For Alice:** check the new Greek strings (`docs/TRANSLATION_REVIEW.md`, "Redesign (inner pages)").
- **API:** unchanged.

**Next:** redesign PR 3 (About & method restyle, final motion and spacing pass).

## 2026-12-03 — Frontend redesign PR 3: About & polish

**Branch:** `feat/redesign-about` (from `main` after PR #44). Plan: `docs/superpowers/plans/2026-12-03-redesign-pr3-about-polish.md`.

- **Alice's request:** the "How it was built" section (AI-assistance note) is removed from the public About page. The disclosure itself belongs in the dissertation, per university policy.
- **About & method:** yellow header; the six method steps grouped under split (1) / compare (2–4) / check (5–6), numbers kept; datasets as cards on phones and a table on wide screens; same wording, the Pima note stays visible.
- **Polish (minors deferred from PR 1–2):** no drop-zone flicker over its own text; "Show details" always controls an existing element; disabled main buttons are plainly grey (muted on sunken 5.57:1 light, 6.92:1 dark); the home card's bar is striped so it cannot be read as a real score; the headline highlighter starts when seen; the "How it works" button border is visible in dark mode.
- **Smaller first load:** main JS **151.0 → 117.6 kB gzip** (data-heavy pages and Motion features load on demand).
- **Tests:** unit 118 · e2e 59 (new: About cards/table by width; focus after a change to a page loaded on demand — fails if the focus retry is removed). typecheck, lint, build pass; `npm audit --omit=dev`: 0 vulnerabilities. Screenshots of all six pages at 360/1280 px, light/dark, EN/EL; no horizontal overflow.
- **API:** unchanged.

**Next:** the redesign is complete. Remaining project work: dermatology CV results, CDC re-run, WP11 part B.

## 2026-12-04 — Dermatology 5-fold CV results (WP6)

**Branch:** `feat/derm-cv-results` (from `main` after PR #45). Runs on clean commit `74357a6`, 2026-12-02 21:03 → 2026-12-03 21:42 UTC (CPU).

- **Records:** 13 new run records (`results/ham10000/runs/`), JSON only; weights stay in the git-ignored `runs/`. Fold 0 of `small_cnn` and `resnet18_frozen` reused from the fold-0 grid (same settings, identical package code).
- **Summary:** `python -m derm_ml.cv_summary` → `results/ham10000/cv_summary.{json,md}`; limitations and run history in `cv_notes.md`. Validation balanced accuracy, mean ± SD over 5 folds: ResNet-18 fine-tuned 0.766 ± 0.019, small CNN 0.599 ± 0.009, frozen ResNet-18 0.562 ± 0.024. Development-CV evidence only; the ISIC 2018 hold-out was not used.
- **Launcher:** `scripts/run_cv.sh` (refuses to run on uncommitted code; failed runs are logged).
- **Run history:** first launch failed at import (launcher bug, nothing trained), fixed in 14 s; an orderly reboot lost one frozen-ResNet run at epoch 2, rerun from scratch.
- **Limitations:** fold 0 chose the learning rates and is a CV fold; the small CNN was still improving at its 20-epoch cap.
- **Tests:** dermatology `pytest -q` 27 passed (new `test_cv_summary.py`: setting match, latest record per fold, missing fold, dirty code, mixed split, mean/sample SD, wording).

**Next (WP7, needs Alice):** confirm ResNet-18 for the refit and its fixed epoch count (CV best epochs 11, 6, 14, 14, 10), then Grad-CAM and the single ISIC 2018 evaluation.

## 2026-12-04 — WP11 part B: dissertation tables and figures

**Branch:** `feat/wp11-tables-figures` (from `main` `b16f1ca`). Built on the laptop from committed records only: no dataset read, no test row rescored, no new result.

- **New:** `machine-learning/reporting/src/thesis_report/{tables,figures,build}.py`. `python -m thesis_report.build` writes `docs/thesis/`:
  - 9 tables (Markdown + CSV): T1 datasets/splits · T2 D5 test results with 95% CIs and the CV estimate · T3 paired differences vs logreg · T4 decision rules (CV-selected model) · T5 top-10 SHAP features · T6 dermatology 5-fold CV · T7 per-class recall · T8 label share by age/BMI band (suppression kept) · T9 COVID forecast accuracy.
  - 8 figures (PNG 200 dpi + SVG, Okabe–Ito colours): F1 test PR-AUC · F2 paired differences · F3 SHAP · F4 calibration (marker area ∝ bin size) · F5 derm per-fold balanced accuracy · F6 per-class recall · F7 BMI bands (Early Stage has no BMI) · F8 COVID MASE by horizon.
  - `README.md` index (captions with the required caveats: Pima not confirmatory, development CV only for dermatology, not population prevalence, reporting series not infections, WHO citation) and `MANIFEST.json` (output → source records with SHA-256, run id, commit).
- **Found while plotting:** in the WHO record, simple exponential smoothing has exactly the naive errors for every country and horizon (difference 0.0); F8 draws naive underneath and labels SES "(= naive)". Not investigated further (COVID package unchanged).
- **Determinism:** two builds into separate folders are byte-identical, including PNG and SVG. `--check` regenerates text outputs and fails if stale.
- **Tests:** reporting `pytest -q` 17 passed (12 new): values equal the records (anchor: CDC hist_gb 0.433 [0.421, 0.445]), exactly one ★ per dataset = CV-selected model, CI-excludes-0 flag, suppressed cells stay suppressed, CSV round-trip, figures render deterministically, committed outputs up to date, manifest hashes match.
- **Repo config:** `matplotlib==3.11.2` pinned in `reporting/requirements-dev.txt` (CI job now also checks the thesis outputs). `.gitignore`: narrow exception `!docs/thesis/tables/*.csv` (aggregate tables only); dataset CSVs remain ignored (checked).
- **Greek version (same branch):** `thesis_report/i18n.py` holds every label and caption in English and Greek; `docs/thesis/el/` has the Greek tables (decimal comma, `.` thousands, `·` between interval bounds; Greek CSVs use `;`) and figures (Greek labels, decimal-comma ticks). Terms reuse `docs/TRANSLATION_REVIEW.md` and the app dictionary; new terms added there as drafts (notably accuracy = «ορθότητα», because the app uses «ακρίβεια» for precision). English tables and figures unchanged except F6 (legend moved above the bars so long names never cover them). Tests 22 passed (5 new: key parity EN/EL, identical numbers EN vs EL in every cell, Greek formats, Greek CSV round-trip, number helper). Two builds byte-identical; `--check` 39 text outputs + 32 figure files.

**For Alice:** review wording of captions; choose which tables/figures go in Chapter 5 vs the appendix (T9 has 96 rows: appendix). Dermatology entries will need re-running after WP7 (ISIC 2018 evaluation).

## 2026-12-05 — WP11: CDC re-run and difference magnitudes

**Branch:** `feat/rerun-magnitude` (from `main` after PR #47). Re-run on clean `b16f1ca`, 2026-12-05 17:10 → 17:55 UTC.

- **CDC re-run:** frozen split, descriptive statistics and SHAP identical; the D5 test-score file is byte-identical, and every metric matches. 14 fields differ, all logistic-regression thresholds: CV 12 (max relative difference 9.7e-14), D5 2 (4.4e-16). Rounding-level; no reported number changes. Explained in `REPRODUCE.md` ("Known differences").
- **Report change:** `RERUN.md` now shows the largest relative difference when a check differs only in numbers. The verdict stays exact. The 2026-12-05 record got the new field by recomputing each comparison with the same `check()` on the same files; the run was not repeated, and all stored verdicts and difference lists matched before the field was added.
- **Tests:** reporting `pytest -q` 25 passed (3 new: magnitude only for numeric differences, `check()` records it, the report shows it and keeps "differs").

**Next:** WP7 (needs Alice: ResNet-18, ~11 epochs), then the dermatology re-run.

## 2026-12-05 — WP7 part A: hold-out protocol and code (decision #41)

**Branch:** `feat/derm-holdout-protocol` (from `main` after PR #48). No test image has been scored; this PR fixes the protocol first.

- **Alice's decision #41:** final model ResNet-18 fine-tuned, lr 3e-4, fixed 11 epochs, refit on all 10,015 development images; only this model is scored on ISIC 2018 (option a).
- **`derm_ml/holdout.py`:** write-once; checks the refit (settings, clean code, weights SHA-256) before any test label is read; checks the label checksum; excludes only `ISIC_0035068`; metrics with 95% lesion-bootstrap intervals; per-image scores; "same-source external test set" wording.
- **`derm_ml/gradcam.py`:** Grad-CAM on the last ResNet block, no new dependency; runs only after the hold-out record exists; first 3 test images per class by id; images stay in git-ignored `runs/gradcam/`.
- **`train.py`:** run records now store the weights' SHA-256 (the README already claimed it; it was missing).
- **Tests:** dermatology `pytest -q` 43 passed (16 new: refit checks, label checks, lesion resampling, write-once, label-read order, Grad-CAM shape/target/hooks/selection/refusal).

**Next:** after merge, refit on the clean commit (~1.5 h CPU), then the one-time evaluation and Grad-CAM (PR B with records and the model card).

## 2026-12-07 — WP7 part B: refit, one-time ISIC 2018 evaluation, Grad-CAM, model card

**Branch:** `feat/wp7-results` (from `main` `fbf691b`). Runs on clean `fbf691b` (decision #41).

- **Refit:** `resnet18-foldall-lr0.0003-20261206T193135Z`, all 10,015 development images, 11 epochs, 2026-12-06 19:31 → 20:58 UTC (CPU, ~7–9 min/epoch). A first attempt (2026-12-05 18:38 UTC) stopped at epoch 2 when the Claude session ended; it wrote no record and no weights, and the test set was not touched. The restart ran detached from the session. Weights stay git-ignored; their SHA-256 is in the record. (The record's generic `note` field says "Development-CV evidence only", the text every training run writes; for this refit the evidence status is given by the hold-out record and the model card.)
- **One-time evaluation:** 2026-12-06 20:59 → 21:00 UTC, `holdout.py` checks passed (settings, clean code, weights hash, label checksum). 1,511 images / 1,222 lesions; `ISIC_0035068` excluded. Balanced accuracy **0.774 [0.735, 0.810]** (development CV 0.766 ± 0.019), macro-F1 0.708 [0.667, 0.742], macro AUROC 0.960 [0.952, 0.967], accuracy 0.758 [0.733, 0.782]. Precision below 0.5 for `mel` (0.447; 118 of its 147 wrong predictions are `nv`) and `akiec` (0.457). Same-source external test set; not a diagnosis.
- **Grad-CAM:** 21 images (first 3 per class by id), 2026-12-06 after the evaluation; 14 of the 21 predicted correctly. Local only (`runs/gradcam/`, git-ignored, CC BY-NC images); one overlay inspected (map on the lesion). No figure committed; Alice decides.
- **Model card:** new `derm_ml/model_card.py` writes `results/ham10000/model_card_resnet18.md` from the three records after cross-checking them; low-precision classes and the largest confusions are computed from the confusion matrix, not written by hand. `--check` fails on a stale card.
- **Tests:** dermatology `pytest -q` 54 passed (11 new; 21 warnings, the same as before, from tiny synthetic classes).

**Next:** WP8 (connect this model to the image page), WP10 re-check, WP11 dermatology re-run.

## 2026-12-07 — WP8: the real dermatology model in the app (ONNX)

**Branch:** `feat/wp8-real-cnn` (from `main` `fbf691b`). Alice chose ONNX + onnxruntime over PyTorch in the backend.

- **Export:** new `derm_ml/export_onnx.py`. It re-checks the refit (settings, clean code, weights SHA-256), exports one ONNX file (git-ignored), and checks parity on the first 64 development images (never a test image): PyTorch + torchvision evaluation transform vs the backend's own preprocessing + onnxruntime. Result: max |Δp| 1.6e-6, 64/64 same class. Manifest `results/ham10000/onnx_export.json` (export run on clean `cc5cc9c`). No new evaluation.
- **Backend:** `services/dermatology_onnx.py` (preprocessing identical to training evaluation, SHA-256-pinned loading, softmax). `POST /api/v1/dermatology/analyze` returns the 7 class scores and the highest class when `backend/models/dermatology_resnet18.onnx` (or `ALIK_DERMATOLOGY_MODEL_PATH`) is the pinned file; the placeholder when no file exists; 503 for any other file. Images are still never stored. ~30 ms per image on CPU after loading. Dependency: `onnxruntime` (backend); `onnx` for tests only.
- **Frontend (EN/EL):** a score table (highest first, plain numbers, no percentages or bars) with the caption "uncalibrated; not probabilities of disease", the class names, the model's test caveat (balanced accuracy 0.774; more than half of melanoma predictions wrong) and "any image gets scores for these 7 classes". Page texts no longer say the model is pending. New Greek terms added to `TRANSLATION_REVIEW.md` as drafts.
- **Tests:** backend 70 passed (16 new; tiny ONNX graphs built in memory); dermatology 62 passed after merging main with PR #50 (8 new, incl. backend-preprocessing = torchvision on 5 image shapes); frontend unit 121 passed (3 new); e2e 60 passed (1 new: the real backend with a synthetic ONNX model built at start-up, score table, axe scan, Greek). CI e2e job now installs `backend/requirements-dev.txt` (onnx for the synthetic model).
- **Manual check:** real model, local backend + dev server: light, dark and 360 px screenshots; table readable, no overflow.
- **Not changed:** the static site (no backend, no model) keeps the upload checks only; `/api/v1/info` module statuses are still the old snapshot (all modules), left for a separate change.

**Next:** WP10 (manual accessibility pass with the real model), WP11 dermatology re-run.

## 2026-12-07 — WP10: accessibility pass with the real model

**Branch:** `feat/wp10-a11y-pass` (from `main` `9dd7d0a`). Report: `docs/accessibility/WP10_A11Y_PASS.md`.

- **Checked (real model, local):** axe on the dermatology result view (EN/EL × light/dark: 0 violations); reflow at 320 px (all pages, EN/EL: pass); text spacing 1.4.12 (failed on 4 views → fixed); keyboard order, focus ring and file chooser (pass); accessibility tree of the result (pass).
- **Fixed:** focus was lost after submitting both demos (button disabled while loading). Now `aria-disabled` keeps focus and the result heading receives focus; result `aria-live` removed to avoid double announcement. Text-spacing overflow: body `overflow-wrap: break-word`, hyphenated page headings, wrapping badge rows in the module grid (Greek home page was 331 px).
- **Tests:** frontend unit 123 passed (2 new: focus kept and moved, double submit ignored); e2e 64 passed (4 new: reflow + spacing EN/EL on every page, keyboard-only dermatology flow, diabetes focus). The EL reflow test was confirmed to fail without the badge fix. Build and lint pass.
- **Manual (Alice):** one real screen-reader run, browser zoom 200/400%, one phone upload; checklist in the report.

**Next:** WP11 dermatology reproducibility re-run from clean `main`.

## 2026-12-07 — WP11: dermatology re-run (reproducibility)

**Branch:** `feat/wp11-derm-rerun` (from `main` `4ea8ff3`).

- **`thesis_report.rerun --dermatology`:** repeats the frozen split, recomputes the CV summary from the committed fold records, refits with the committed refit's exact settings (~1.5 h CPU) and evaluates that refit on ISIC 2018 (record + per-image scores), all in `--work`; compares each with the committed record. The 5-fold CV (~25 h) is not retrained (stated in `REPRODUCE.md`). Run with the dermatology environment's Python.
- **Comparison:** `commit` and `weights_file` are now treated as run-identifying fields (like run ids); records that are lists (the CV summary) are handled.
- **Docs:** `REPRODUCE.md` gains the dermatology data, commands and what the re-run covers.
- **Tests:** reporting `pytest -q` 30 passed (5 new). Smoke run (1 epoch, 64 images, scratch dir): split and CV summary identical; refit and ISIC checks run end to end and differ, as expected for a smoke model.

- **Full re-run:** from clean `bb4e75f`, detached, 2026-12-07 11:00 → 12:15 UTC. **4/4 identical**: frozen split, CV summary, refit (weights SHA-256 `5cffce0e…` equal to the committed refit) and the ISIC 2018 record; the per-image test-score file is byte-identical. Record `docs/reproducibility/rerun-20261207T121529Z.json`, section in `RERUN.md`. The CV folds were not retrained.

**Next:** Alice's items (translation review, Chapter 5 tables, Grad-CAM figures, WP10 manual checks, AI disclosure); then writing.

## 2026-12-07 — Final checks and Chapter 5 material

**Branch:** `feat/final-checks` (from `main` `c84db11`). Alice's AI-use disclosure (to be written together) and the supervisor check are not part of this.

- **Accessibility (WP10 follow-up):** browser zoom 200% and 400% (CSS 640×400 and 320×200 at device scale 2 and 4) on every page, EN and EL, with real results: 48/48 pass (no sideways scrolling, nothing clipped, no fixed bars). Emulated Pixel 7 and iPhone 13 (touch, Greek): image upload and diabetes demo pass; focus lands on the result. Not done: a real screen reader (Orca is installed, but a nested desktop with simulated keys would not be a trustworthy test). Report updated.
- **Module statuses (`/api/v1/info`, home page):** were still "planned" for delivered work. Now diabetes, dermatology, analytics, explainability and forecasting are `available`; COVID classification is the new status `deferred` (decision #36). Descriptions updated in the backend, EN and EL.
- **Translation review pass:** two fixes. akiec «υπερκερατώσεις» (hyperkeratosis) → «κερατώσεις». One term for precision («θετική προγνωστική αξία»; the About page said «ακρίβεια»). Six suggestions are listed for Alice (not applied). Final approval stays with Alice.
- **Dissertation tables:** new T10 (one-time ISIC 2018 result of the final model), T11 (per-class recall/precision on the test set) and F9 (test confusion matrix), EN and EL. T1 now shows the dermatology test set. T6/F5 captions and both READMEs no longer say the hold-out is unused. Numbers match the hold-out record and this log (balanced accuracy 0.774 [0.735, 0.810]; mel precision 0.447). Existing PNGs re-encoded with identical pixels were restored to keep the diff clean.
- **Chapter 5 plan:** `docs/CHAPTER5_PLAN.md`, a proposed main-text/appendix split by research question, plus the Grad-CAM recommendation. Grad-CAM: licence CC BY-NC 4.0 allows non-commercial use with attribution. Candidate figures (first image per class by the pre-declared rule: 4 right, 3 wrong; and all 21) exist only locally in `runs/gradcam/` and are not committed.
- **Tests:** backend 71 passed (1 new); frontend unit 123 passed; e2e 64 passed; reporting 33 passed (3 new); lint, typecheck and build pass.

**Next (Alice):** approve or reject the translation suggestions; choose from the Chapter 5 plan; decide on Grad-CAM; one real screen-reader run; then the AI-use disclosure (together) and the supervisor check.

## 2026-12-07 — Static site: dermatology model in the browser

**Branch:** `feat/static-derm-onnx` (from `main` `f820535`). Alice approved publishing the model (decision #42).

- **In-browser model:** `frontend/src/lib/dermatologyBrowser.ts` runs the decision #41 ONNX model with ONNX Runtime Web (WebAssembly, one thread, loaded only when an image is checked). Same checks (JPEG/PNG by content, type mismatch, animated PNG, 32–4096 px), same response object and texts as `POST /api/v1/dermatology/analyze`. The model file is used only if its SHA-256 matches the pinned value. The image is never uploaded.
- **Preprocessing:** `frontend/src/lib/dermatologyPreprocess.ts` ports Pillow's bilinear resize (fixed-point coefficients, pass order from `Resample.c`), the centre crop (Python rounding) and the ImageNet normalisation. A fixture from the backend's own `preprocess` (`frontend/scripts/make_derm_preprocess_fixture.py`, 4 image sizes) is matched within 1e-6.
- **Parity check (real model, not committed):** 20 development images (first 20 HAM10000 ids; no test images), backend endpoint vs headless Chromium: 20/20 identical responses (scores to 4 dp, predicted class, texts). About 140 ms per image after the first. Production build under the Pages base path: model, ONNX Runtime and wasm load; no request other than GET.
- **Static UI:** the upload is enabled on the static site, with its own privacy text (never uploaded; about 45 MB download once). Removed the "not available in this static demo" texts. EN + EL; new Greek strings listed in `TRANSLATION_REVIEW.md`.
- **Module cards (home):** each module links to the page where it can be seen (explainability: diabetes page, under "Show details"; forecasting and age/BMI: analytics). COVID classification (deferred) has no link.
- **Pages workflow:** downloads `dermatology_resnet18.onnx` from release `dermatology-model-v1` and checks its SHA-256 (a mismatch fails the build; a missing release only warns). A test checks that the workflow, the browser code, the backend and the export manifest pin the same SHA-256.
- **Tests:** frontend unit 136 passed (13 new or rewritten); e2e 64 passed; lint, typecheck and build pass.

**Manual step:** create the release `dermatology-model-v1` with the ONNX file before (or right after) merging; until then the live site says the model is not available.

## 2026-12-07 — WP10: real screen-reader run (Alice)

- **NVDA on Chrome, Windows**, live static site (`main` `8efdbcb`), keyboard only: start of page, dermatology upload and score table, diabetes form and result, and Greek. **All tests OK.** Recorded in `docs/accessibility/WP10_A11Y_PASS.md`. Only NVDA + Chrome were tested.
- With this, the engineering work packages are complete; what remains is writing, plus the AI-use disclosure (written together with Claude) and the supervisor check.

