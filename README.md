# Healthcare AI — Alice's BSc Thesis

**Thesis owner:** Alice (Αλίκη Κλήμη).  
**Technical collaborator:** Partner (implementation support only, subject to supervisor/university academic integrity guidance).  
**Supervisor named in proposal:** Βασίλειος Στεφανίδης.

Research prototype to evaluate: diabetes classification from measurements; dermoscopic-image classification; input validation; age/BMI dataset analytics; model comparisons; SHAP; Grad-CAM; exploratory COVID-19 classification; and time-series forecasting where suitable longitudinal data exists.

## Status
Planning / scaffold. No models trained and no medical claims verified. **Not for diagnosis or medical decisions.**

## Stack (proposed)
React + TypeScript; Python + FastAPI; Python ML tools; PostgreSQL for metadata (not patient records by default).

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
```

Configuration is via environment variables; see `backend/.env.example` (prefix `ALIK_`) and `frontend/.env.example`. Real `.env` files, datasets, model weights and medical images are git-ignored and must never be committed.

## Start
1. Read `docs/PROJECT_SCOPE.md` and `docs/ARCHITECTURE.md`.
2. Track work using GitHub Issues and the project board (`docs/GITHUB_SETUP.md`).
3. Review data provenance and license before downloading or committing datasets.
4. Implement input contracts and mock prediction outputs before training any model.

No personal patient data or identifiable images should be stored in this repository.
