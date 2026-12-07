# Healthcare AI — Alice's BSc Thesis

**Thesis owner:** Alice (Αλίκη Κλήμη).  
**Technical collaborator:** Partner (implementation support only, subject to supervisor/university academic integrity guidance).  
**Supervisor named in proposal:** Βασίλειος Στεφανίδης.

Research prototype to evaluate: diabetes classification from measurements; dermoscopic-image classification; input validation; age/BMI dataset analytics; model comparisons; SHAP; Grad-CAM; exploratory COVID-19 classification; and time-series forecasting where suitable longitudinal data exists.

## Status
Early research prototype. **Not for diagnosis or medical decisions; no medical claims verified.**

- **Diabetes (formal results):**
  - The app shows the D5 final-test results for CDC, Early Stage and Pima, generated from committed records.
  - Its demo runs the D5 Pima logistic regression: `POST /api/v1/diabetes/d5/predict`, or in the browser for the static site.
  - The model is exported as JSON parameters, with no pickle (decision #40).
- **Experiment 0 (historical proof of concept):** a Logistic Regression on the Pima dataset, still served by `POST /api/v1/diabetes/predict`. Exploratory result only: accuracy 0.7078 on a test set that has since been inspected. See `docs/experiments/EXPERIMENT_000_PIMA_POC.md`.
- **In progress:** a leakage-safe benchmark harness for the diabetes datasets (`machine-learning/diabetes/`).
- **Dermatology (formal result):** a fine-tuned ResNet-18 trained on HAM10000 and evaluated once on the ISIC 2018 Task 3 test set: balanced accuracy 0.774 [0.735, 0.810] (`machine-learning/dermatology/results/ham10000/model_card_resnet18.md`). The local backend runs its ONNX export at `POST /api/v1/dermatology/analyze`. The static site runs the same ONNX model in the browser (decision #42).
- **Planned:** conditional modules (see `docs/claude/MASTER_ROADMAP.md`).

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

The Experiment 0 endpoint returns 503 until a locally trained model exists at `backend/models/diabetes_model.joblib` (or `ALIK_DIABETES_MODEL_PATH`).

The D5 endpoint returns 503 until its parameters exist at `backend/models/pima_d5_logreg.json` (or `ALIK_DIABETES_D5_PARAMS_PATH`). Export them from development rows only. They are fitted parameters, so they are git-ignored:

```bash
cd machine-learning/diabetes
PYTHONPATH=src python -m diabetes_ml.export_app params \
  --out ../../backend/models/pima_d5_logreg.json --out ../../frontend/public/models/pima-d5-lr.json
```

The dermatology endpoint returns the placeholder (no class, no scores) until the ONNX research model exists at `backend/models/dermatology_resnet18.onnx` (or `ALIK_DERMATOLOGY_MODEL_PATH`). The server refuses (503) a file whose SHA-256 differs from the hash pinned in `backend/app/services/dermatology_onnx.py`. Like all weights it is git-ignored; it is trained on CC BY-NC data, so it is not published:

```bash
cd machine-learning/dermatology   # needs the refit weights in runs/ (decision #41)
PYTHONPATH=src python -m derm_ml.export_onnx --refit results/ham10000/runs/<refit>.json
cp runs/<refit>/model.onnx ../../backend/models/dermatology_resnet18.onnx
```

### Static demo (GitHub Pages)

`.github/workflows/pages.yml` publishes a backend-free showcase build (`VITE_DEMO_MODE=static`). The D5 Pima logistic regression is evaluated in the browser (`frontend/src/lib/pimaModel.ts`); inputs never leave the device. The module list is a build-time snapshot of `/api/v1/info`.

The model parameters count as weights, so they are **not committed**: export them locally and store them as a repository secret.

Export them with the `export_app params` command above; it writes `frontend/public/models/pima-d5-lr.json`, which is git-ignored.

One-time admin setup:
1. Settings → Pages → Source **GitHub Actions**.
2. Settings → Secrets and variables → Actions → add the secret `PIMA_D5_MODEL_JSON`, set to the contents of that file.

The older `PIMA_MODEL_JSON` (Experiment 0) is no longer used. Without the secret the site still deploys and the demo reports the model as unavailable.

The dermatology model also runs in the browser (`frontend/src/lib/dermatologyBrowser.ts`, ONNX Runtime Web); the image never leaves the device. Its ONNX file (about 45 MB) is **not committed** either: it is the asset `dermatology_resnet18.onnx` of the GitHub release `dermatology-model-v1`, which the workflow downloads and checks against the pinned SHA-256. Without the release the site still deploys and the dermatology demo reports the model as unavailable. To try it locally, copy `backend/models/dermatology_resnet18.onnx` to `frontend/public/models/` (git-ignored).

Local preview of the Pages build: `cd frontend && VITE_DEMO_MODE=static BASE_PATH=/healthcare-ai-thesis/ npm run build && BASE_PATH=/healthcare-ai-thesis/ npm run preview`.

Configuration is via environment variables; see `backend/.env.example` (prefix `ALIK_`) and `frontend/.env.example`. Real `.env` files, datasets, model weights and medical images are git-ignored and must never be committed.

## Start
1. Read `docs/PROJECT_SCOPE.md` and `docs/ARCHITECTURE.md`.
2. Track work using GitHub Issues and the project board (`docs/GITHUB_SETUP.md`).
3. Review data provenance and license before downloading or committing datasets.
4. Follow `docs/claude/ML_EXPERIMENTAL_PROTOCOL.md` for any new experiment; record decisions in `docs/claude/DECISIONS.md`.

No personal patient data or identifiable images should be stored in this repository.
