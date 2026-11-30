# Project Context and Source-of-Truth Hierarchy

Updated: 2026-11-30. This is a handoff snapshot, not an assurance of current repository state. **Always recheck git.**

## Identity and academic ownership

- Research project: **ΑΛΙΚΑΝΤΖΑΡΟΣ** / *Healthcare System: Εκτίμηση Ασθενειών με Βαθιά Μηχανική Μάθηση*.
- Dissertation owner: **Alice** (Αλίκη). Partner assists technically; academic credit and disclosure must follow supervisor and UEL/Metropolitan rules.
- Supervisor named on Alice's actual submitted proposal: **Βασίλειος Στεφανίδης**. The generic supplied thesis template may show a different example supervisor; do not replace the actual proposal with template examples.
- Repository: `https://github.com/alikiklimi/healthcare-ai-thesis` (private; use local clone).
- The thesis is separate from **FlexPro Intelligence**. Never incorporate FlexPro requirements or code into this project without an explicit request.

## Scope as written in Alice's proposal

The proposal describes a health-support prototype accepting health measurements, symptoms and medical images (including optional photo capture), using tabular deep neural networks and CNNs to investigate disease-related classifications; examples include diabetes and COVID-19. It also mentions anonymous analysis and predictions of disease-related percentages by age. It explicitly says the app does **not** diagnose or replace a doctor. Proposed technologies are illustrative; the actual repository uses React/FastAPI, not the proposal's Streamlit/Flask suggestions. Forecasting is only scientifically legitimate if there are suitable longitudinal data and a defensible target.

No clinical approval, data collection consent, dataset redistribution license, or permission to process identifiable health data is assumed.

## Confirmed connected GitHub snapshot on 2026-11-30

- Frontend: React + TypeScript + Vite; main diabetes form at `frontend/src/components/DiabetesDemo.tsx`.
- Backend: FastAPI; `/api/v1/diabetes/predict` endpoint in `backend/app/api/v1/endpoints/diabetes.py`, schema `backend/app/schemas/diabetes.py`, model service `backend/app/services/diabetes_model.py`; API router includes diabetes.
- PoC training: `machine-learning/diabetes/training/train_pima.py`, using the headerless `pima-indians-diabetes.csv`, stratified 80/20 split, zero-to-missing outside pipeline, imputer/scaler plus Logistic Regression, and `joblib.dump(..., 'diabetes_model.joblib')` to CWD.
- The Pima training script contains `import probability` although it is not otherwise used; investigate/remove if inappropriate.
- The inference service expects `backend/models/diabetes_model.joblib`; training output location does not automatically match it. Inference also independently replaces zeros with NaN; eliminate this training/inference drift in the new formal pipeline while preserving the proof of concept.
- Repo README and backend module docstrings still claim that no models/inference exist; update stale statements only after verifying actual behavior.
- Existing Git ignore excludes `*.csv`, model binaries, `data/`, raw images and secrets. Do not weaken global exclusions broadly. Whitelist only safe aggregate reports if needed.
- `docs/DATASET_COMPARISON.md` was not present on GitHub `main` at last check; it may still be uncommitted locally. Do not overwrite local work or assume it is lost.

**Resolved 2026-11-30** (see `WORK_LOG.md`, `DECISIONS.md`): the `probability` import was unused and has been removed; the training script takes CLI paths and writes to `backend/models/` by default; the API returns 503 when the model is missing; stale README/docstrings were corrected; `DATASET_COMPARISON.md` was only an empty placeholder (confirmed by the user). Training/inference zero-handling drift remains for the PoC by design and is removed in the benchmark harness.

## Historical Experiment 0 (reported in the project conversation)

Dataset: 768 observations, 8 features, binary Outcome. Train/test 614/154 stratified. Original PoC test accuracy 70.78% (109/154); positive precision ~60%; positive recall 50%; F1 ~0.55; confusion matrix `[[82,18],[27,27]]`. An interactive React demo returned class 0 and positive score 27.6% for a synthetic example. These are exploratory results, not clinically validated probabilities. **Do not reassign the historical figures to a newly retrained model.**

## Source hierarchy

1. Current local source, tests, git state and actual training logs for what is implemented.
2. Alice's actual proposal and relevant university requirements for academic scope.
3. Approved research decisions in versioned docs.
4. These handoff documents for intentions and history.

If sources conflict, explicitly report the discrepancy and propose a resolution. Never invent approvals.
