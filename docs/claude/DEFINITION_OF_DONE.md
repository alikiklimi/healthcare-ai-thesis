# Definition of Done — Scientific, Engineering and Academic Gates

**Model accuracy is not a completion percentage.** These gates measure completion by verifiable evidence, not by whether a chosen threshold was reached.

## Gate 0 — Stable historical PoC

- [ ] Existing `train_pima.py` understood and made runnable or documented as historical code.
- [ ] Historical run preserved with original metrics and confusion matrix; no claim that reworked model reproduces results without actually checking.
- [ ] Inference path, model-path configuration, preprocessing, schema and frontend form traced and smoke-tested.
- [ ] Readme stale claims corrected; no uncommitted work overwritten.

## Gate 1 — Dataset selection and ethics

- [ ] Exact source, citations, terms, target definitions and checksums recorded for chosen diabetes datasets.
- [ ] Pima historical provenance and redistribution question explicitly resolved/documented.
- [ ] CDC binary/3-class selection signed off.
- [ ] No raw medical data, secrets or artifacts committed.

## Gate 2 — Experiment protocol

- [ ] Splits and groups documented and frozen before official comparisons.
- [ ] Leakage-tested transformations and no final-test hyperparameter optimization.
- [ ] Baselines, selection criteria, tuning budget, seed policy and uncertainty reporting defined.
- [ ] Model-training and inference transformations verified equivalent.

## Gate 3 — Diabetes research

- [ ] Baseline and neural-network models trained on approved datasets.
- [ ] Within-dataset comparisons use compatible splits and metrics.
- [ ] Positive-class semantics, false negatives, calibration and limitations shown.
- [ ] Final test evaluation documented honestly; SHAP caveats included.
- [ ] Models versioned, safe artifact storage, deployable demo tested.

## Gate 4 — Dermatology and proposal scope

- [ ] Image dataset use, image modality, class taxonomy and group-aware splitting approved.
- [ ] Baseline CNN and pretrained CNN compared; errors and per-class metrics documented.
- [ ] Grad-CAM interpretation limited appropriately; image upload/capture validated and non-retentive by default.
- [ ] COVID/analytics/forecasting feasibility and any scope deferral recorded with supervisor approval.

## Gate 5 — Application reliability

- [ ] API contract tests, frontend UI tests, integration path, input validation, missing-model behavior and upload limits tested.
- [ ] Accessibility/basic usability and privacy/security risks addressed.
- [ ] Demo uses only permitted/synthetic inputs; no diagnostic claims or unvalidated probability language.

## Gate 6 — Dissertation completion

- [ ] Chapter 1 Introduction: objective/scope/research questions.
- [ ] Chapter 2 Literature review: primary citations and critical comparison.
- [ ] Chapter 3 Methodology: exact datasets, splits, pipelines, metrics, ethics and protocol.
- [ ] Chapter 4 Implementation: architecture, excerpts, real screenshots, issues and solutions.
- [ ] Chapter 5 Results: all relevant metrics, uncertainty, baselines and failure cases.
- [ ] Chapter 6 Discussion: RQ answers, limitations, conclusions and future work.
- [ ] Bibliography and appendices consistent; code/data acquisition/reproduction instructions complete.
- [ ] Generative AI and engineering assistance disclosed as required.
- [ ] Supervisor review / official submission criteria confirmed.

## Reporting template for each milestone

**Evidence:** link to local file/commit/run. **Status:** completed / partial / blocked. **Verification:** exact command and outcome. **Known limitations:** factual list. **Next action:** one bounded task. Do not tick boxes because a roadmap target date has passed.
