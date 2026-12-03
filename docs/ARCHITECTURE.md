# Architecture v0.1

Browser (React/TypeScript) -> HTTPS -> FastAPI -> validated preprocessing -> versioned local model artifact -> prediction response.

FastAPI -> PostgreSQL (model versions, experiment metadata and published aggregates only). Public research datasets live in local/controlled research storage; images and trained weights outside Git by default.

Training is OFFLINE and produces model, preprocessing pipeline, version and evaluation report. Inference never retrains. Explanations have their own optional endpoints, and are labelled model-based explanations.

## Proposed API (contracts to finalize after dataset selection)
- POST `/api/v1/diabetes/predict` (Experiment 0, joblib artifact)
- POST `/api/v1/diabetes/d5/predict` (D5 Pima logistic regression, JSON parameters; implemented, WP4)
- POST `/api/v1/dermatology/classify`
- POST `/api/v1/covid/predict`
- POST `/api/v1/explain/diabetes`
- POST `/api/v1/explain/dermatology`
- GET `/api/v1/analytics/age-bmi`
- GET `/api/v1/research/model-comparisons`
- GET `/api/v1/forecast`
- GET `/health`

Do not finalize diabetes request fields before selecting a dataset. Prevent over-claiming calibrated probabilities. Upload validation should check MIME, decode format, dimensions, file size, and supported image modality. Avoid logging raw medical inputs.
