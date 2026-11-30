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
