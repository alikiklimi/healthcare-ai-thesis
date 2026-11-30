# ΑΛΙΚΑΝΤΖΑΡΟΣ — Claude Code Repository Instructions

This repository is Alice's UEL / Metropolitan College undergraduate research dissertation: **Healthcare System: Εκτίμηση Ασθενειών με Βαθιά Μηχανική Μάθηση**. The project is a **non-diagnostic research prototype**, not a medical device or clinical decision-support service.

## Read before making changes

1. `docs/claude/PROJECT_CONTEXT.md` — verified repository state, ownership and boundaries.
2. `docs/claude/MASTER_ROADMAP.md` — 24-week delivery plan, scope gates and priorities.
3. `docs/claude/ML_EXPERIMENTAL_PROTOCOL.md` — binding experiment-design constraints.
4. `docs/claude/DATASET_REGISTRY.md` — exact-source verification and data permissions.
5. `docs/claude/ENGINEERING_STANDARDS.md` — architecture, code quality, security and tests.
6. `docs/claude/DEFINITION_OF_DONE.md` — measurable completion gates.

When asked to start the training workstream, read `docs/claude/MASTER_PROMPT.md` and execute **only the next approved, bounded milestone**.

## Non-negotiable instructions

- Inspect the repository and `git status` before touching files. Source code is the source of truth; these documents may be stale. Identify discrepancies.
- Preserve the functioning React ↔ FastAPI ↔ diabetes proof of concept. Make small, reviewable changes and keep APIs backward-compatible unless clearly warranted.
- **Do not commit** medical records, identifiable images, raw datasets, training weights, `.joblib` files, secrets, `.env`, or generated virtual environments.
- Never load unknown or untrusted pickle/joblib files; do not execute arbitrary retrieved training scripts.
- No medical claims, diagnostic recommendations, claims of validated risk percentages or invented evaluation scores.
- Do not leak data: split first; fit imputation, scaling, feature selection, resampling, and threshold selection on training/validation folds only. Final test data remain held out.
- Preserve the Pima Logistic Regression proof of concept as `Experiment 0`, and distinguish it from new formal experiments. Its previous test set has already been inspected.
- Use dataset-specific inputs and target definitions. Do not concatenate Pima, CDC, and Early Stage datasets by force or compare their scores as equivalent tasks.
- Academic integrity: Alice is the dissertation owner. Engineering support and AI assistance must be disclosed per university policy. Do not fabricate references or write final academic conclusions unsupported by experiments.
- Document changes in English for technical artifacts; use clear Greek explanations for Alice when requested.
- Before substantial code changes, produce a short plan and list affected files. After changes, run the relevant checks and report exact outcomes, failures and remaining manual steps.
- **Never** automatically push, merge, delete branches, upload files, download unapproved datasets, or make large architectural changes without explicit approval.
- Treat the roadmap as a plan, not blanket authorization for every feature. Seek supervisor agreement for materially changing proposal scope.

## Existing architectural direction

Frontend: React + TypeScript + Vite. Backend: FastAPI/Python. ML: scikit-learn and a planned tabular MLP, with CNN transfer learning for dermatology. Prefer a separate `machine-learning/diabetes/` research package over mixing training code into API services. Keep inference small and testable.

## Session response format

1. **Observed repo facts:** branches, relevant files and current behavior.
2. **Next milestone:** acceptance criteria and planned edits.
3. **Implementation:** concrete scoped changes.
4. **Verification:** commands actually run and exact results.
5. **Handoff:** changed files, limitations, next task and Alice-friendly explanation.
