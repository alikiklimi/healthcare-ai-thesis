# Healthcare AI — Alice's BSc Thesis

**Thesis owner:** Alice (Αλίκη Κλήμη).  
**Technical collaborator:** Partner (implementation support only, subject to supervisor/university academic integrity guidance).  
**Supervisor named in proposal:** Βασίλειος Στεφανίδης.

Research prototype to evaluate: diabetes classification from measurements; dermoscopic-image classification; input validation; age/BMI dataset analytics; model comparisons; SHAP; Grad-CAM; exploratory COVID-19 classification; and time-series forecasting where suitable longitudinal data exists.

## Status
Early research prototype. **Not for diagnosis or medical decisions; no medical claims verified.**

- **Experiment 0 (historical proof of concept):** a Logistic Regression on the Pima dataset, served by `POST /api/v1/diabetes/predict` and the React demo. Exploratory result only: accuracy 0.7078 on a test set that has since been inspected. See `docs/experiments/EXPERIMENT_000_PIMA_POC.md`.
- **In progress:** a leakage-safe benchmark harness for the diabetes datasets (`machine-learning/diabetes/`).
- **Planned:** dermoscopic CNN, explainability, conditional modules (see `docs/claude/MASTER_ROADMAP.md`).

## Stack
React + TypeScript (Vite); Python + FastAPI; scikit-learn. PostgreSQL for metadata is proposed, not implemented.

## Local development

Requirements: Python 3.12+ and Node 22.22+ (or 24.15+).

```bash
# Backend — http://localhost:8000 (docs at /docs)
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env          # optional
uvicorn app.main:app --reload
pytest

# Frontend — http://localhost:5173 (proxies /api to the backend)
cd frontend
npm install
npm run dev
npm test

# Machine learning — datasets go in git-ignored data/raw/ (see docs/claude/DATASET_REGISTRY.md)
cd machine-learning/diabetes
pip install -r requirements-dev.txt   # exact pinned versions
pytest                                # synthetic data only
# Experiment 0: retrain the PoC model into backend/models/ (run from the repository root)
python machine-learning/diabetes/training/train_pima.py --data data/raw/pima/pima-indians-diabetes.csv
```

The diabetes endpoint returns 503 until a locally trained model exists at `backend/models/diabetes_model.joblib` (or `ALIK_DIABETES_MODEL_PATH`).

### Static demo (GitHub Pages)

`.github/workflows/pages.yml` publishes a backend-free showcase build (`VITE_DEMO_MODE=static`). The Experiment 0 logistic regression is evaluated in the browser (`frontend/src/lib/pimaModel.ts`); inputs never leave the device. The module list is a build-time snapshot of `/api/v1/info`.

The model parameters count as weights, so they are **not committed**: export them locally and store them as a repository secret.

```bash
# from the repository root, after training Experiment 0
python machine-learning/diabetes/training/export_pima_browser.py   # → frontend/public/models/pima-lr.json (git-ignored)
```

One-time admin setup: Settings → Pages → Source **GitHub Actions**; Settings → Secrets and variables → Actions → secret `PIMA_MODEL_JSON` = the contents of that file. Without the secret the site still deploys and the demo reports the model as unavailable.

Local preview of the Pages build: `cd frontend && VITE_DEMO_MODE=static BASE_PATH=/healthcare-ai-thesis/ npm run build && BASE_PATH=/healthcare-ai-thesis/ npm run preview`.

Configuration is via environment variables; see `backend/.env.example` (prefix `ALIK_`) and `frontend/.env.example`. Real `.env` files, datasets, model weights and medical images are git-ignored and must never be committed.

## Start
1. Read `docs/PROJECT_SCOPE.md` and `docs/ARCHITECTURE.md`.
2. Track work using GitHub Issues and the project board (`docs/GITHUB_SETUP.md`).
3. Review data provenance and license before downloading or committing datasets.
4. Follow `docs/claude/ML_EXPERIMENTAL_PROTOCOL.md` for any new experiment; record decisions in `docs/claude/DECISIONS.md`.

No personal patient data or identifiable images should be stored in this repository.
