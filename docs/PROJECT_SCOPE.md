# Project Scope (draft; supervisor discussion pending)

## Academic ownership
This is **Alice's dissertation**, not a joint dissertation. Partner may assist with engineering, but authorship, permitted code contributions, and documentation of assistance must follow supervisor/UEL rules. Do not claim both are thesis students.

## Research question candidates
1. How does a tabular neural network compare with conventional baselines for a specified diabetes dataset?
2. How effectively does a transfer-learning CNN classify a precisely defined set of dermoscopic images?
3. What useful model explanations can SHAP and Grad-CAM provide, and what are their limitations?

## Must-have core
- Dataset provenance and licensing; reproducible training/test splits
- Diabetes: input validation, baseline(s), MLP, metrics/calibration and results page
- Dermoscopic images: upload constraints, baseline/CNN, metrics and results page
- Age/BMI descriptive statistics on designated research dataset
- Documented comparisons and failure modes
- Safe, clear non-diagnostic UI

## Advanced / time-boxed
- SHAP explanations of diabetes classifier
- Grad-CAM for CNN (not a medically validated lesion localization)
- COVID-19: only if suitable labelled data is defensible
- Forecasting: only if genuine time series is available and backtested

## Explicit exclusions (initial version)
- No diagnosis; no medical treatment advice
- No patient accounts or storage of personal medical data by default
- No blanket smartphone-photo validation when trained on dermoscopy
- No unsupported population prevalence claims from convenience samples

## Acceptance criteria
- Independent holdout evaluation and documented baselines
- All user inputs validated, error responses tested
- Model/dataset versions documented and reproducible
- Privacy/ethics risks discussed
- Dissertation authored by Alice, with collaboration declared as required
