# Engineering Standards — Research Software and Application

## Repository change safety

- Inspect Git branch/status and local uncommitted changes first. Avoid unrelated edits, force pushes or deletion. Never auto-merge.
- Prefer small changes, explicit paths and a brief written plan. Update docs/tests with behavior changes.
- Make training experiments reproducible without making the API dependent on notebooks or expensive runtimes.

## Python / training code

- Use a single testable training entrypoint with CLI/config; `Path(__file__)` or explicit paths rather than undocumented working directory dependencies.
- Check dataset existence and schema and produce actionable errors. Fail on missing/reordered features or mismatched label conventions.
- Pin/record interpreter and dependency versions and deterministic random seeds where feasible; warn about GPU nondeterminism.
- Preserve whole preprocessing/model pipeline including zero-to-missing logic. Serialize only trusted local artifacts; do not load untrusted pickles/joblib.
- Store raw data and models outside Git. Save experiment reports in safe tracked formats (Markdown/JSON), adjusting `.gitignore` narrowly if necessary.
- Separate EDA, training, evaluation and production inference; don't import a training script into the API if it runs training at import time.
- Add tests for data validation, zero replacement, serialization roundtrip, feature ordering, probability class index, and train-vs-inference transform equivalence.

## Backend

- Keep FastAPI API v1 router pattern, Pydantic validation and clear error responses. Do not expose stack traces, real medical data, untrusted upload contents, or secrets.
- If model missing, give a safe documented response (e.g. service unavailable), not a crash presented as diagnosis. Never substitute a randomly initialized model.
- Treat prediction scores as **model scores** unless calibration justified; return model ID/version and non-diagnostic warning.
- Ensure test doubles or fixtures permit backend CI tests without real datasets/model binaries.

## Frontend

- Preserve React/TypeScript style and existing Vite scripts. Prefer accessible labels, explicit units and finite numeric validation, with explicit missing-field handling (do not automatically convert an empty string to medically meaningful zero).
- Keep dataset-specific forms; no universal eight-field form for CDC/Early Stage. Respect decimal separators and numeric parsing.
- Distinguish dataset-class prediction from a clinical diagnosis. Include limitations and model version adjacent to results.

## Dermatology and media

- Validate file type by content (not extension only), size, dimension and decoding; reject harmful/oversized payloads. Avoid storing uploaded images unless essential and approved. Scrub or avoid EXIF/metadata exposure.
- Patient- or lesion-level splits when identifiers exist; macro-F1, balanced accuracy and per-class recall. Grad-CAM visualizations are explanatory aids, not validated lesion localization.

## Verification matrix

Before a PR, run what is applicable:

```bash
# backend, from backend/
python -m pytest

# frontend, from frontend/
npm run typecheck
npm test
npm run build

# from repository root
git diff --check
git status --short
```

Use a temporary minimal synthetic fixture to test ML components. If a command can't run, report reason and do not claim it passed.

## Collaboration and records

- Keep an append-only work log and decisions file with dates, rationale and supervisor signoff status.
- Cite original research sources in dissertation artifacts; do not fabricate results, dates, licenses or references.
- Alice is academic author. Encourage understandable explanations and confirm she can reproduce and defend core decisions.
