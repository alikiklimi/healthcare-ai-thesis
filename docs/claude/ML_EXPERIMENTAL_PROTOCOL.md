# Diabetes ML Experimental Protocol — Draft, Approval Required

**Status: PROPOSED; freeze and version before formal comparisons.** This is a protocol template, not proof experiments have run.

## Research questions

- RQ-D1: On each specified diabetes-related dataset, how does an MLP compare with classical and ensemble baselines under matched evaluation conditions?
- RQ-D2: What are the effects of preprocessing, imbalance treatments and threshold choices on recall, false positives and calibration?
- RQ-D3: Which features influence predictions, and what are explanation limitations?

## Dataset decisions

Train Pima, CDC and Early Stage separately; they differ in variables, populations and targets. Never concatenate to create a fictional common target. Record Pima approval status, CDC exact target variant, Early Stage coding, official sources and local checksums in `DATASET_REGISTRY.md`.

## Leakage-resistant evaluation

1. Inspect schema and dataset-level non-label metadata, check group/duplicate information, define unit of analysis.
2. Choose split strategy and seeds **before** model comparison. Prefer patient/subject-aware groups when available; images require lesion/patient-aware partition if IDs exist.
3. Reserve final test ~20% with documented seed for small tabular tasks, with stratification only when appropriate. For CDC, a fixed stratified development/validation/test plan may be more efficient. Do not treat the previously inspected Pima PoC test data as newly untouched.
4. On development data, use stratified 5-fold CV for Pima and Early Stage, optionally repeated; restrict CDC CV/validation based on training cost. Group-aware CV when warranted.
5. All learned preprocessing, feature selection, oversampling and calibration must occur within development folds; final test must never influence these. Use scikit-learn/imblearn pipeline mechanics appropriately.
6. Train a dummy majority/prior baseline. Then Logistic Regression, Decision Tree, Random Forest, Gradient Boosting, SVM where feasible, and MLP (Keras or sklearn with justification). Preserve fair feature preprocessing and compute budget logs.
7. Define model selection metric prospectively. Suggested: maximize CV PR-AUC or recall at a predeclared specificity constraint for binary tasks; report multiple metrics and why. Never claim an arbitrary recall target is clinically approved.
8. Threshold selection and probability calibration use validation-only predictions. After selection, refit on development data and evaluate test exactly once. If further revisions occur, label evaluations exploratory.
9. Report metrics, 95% intervals where feasible (bootstrap respecting groups and dataset structure), confusion matrices, class proportions, variability, failure cases and limitations. Explicitly record tasks with insufficient statistical power.

## Metrics

Binary: confusion matrix, positive precision/recall/F1, negative specificity, accuracy, ROC-AUC, average precision/PR-AUC, calibration/Brier where meaningful. Include majority-class prevalence and positive label semantics.

Multiclass (if CDC 3-class selected): confusion matrix, classwise recall, macro F1, balanced accuracy and appropriate multiclass AUROC if justified; do not use binary metrics blindly.

Never interpret predicted score as patient-level risk without demonstrated calibration and transportability. Never imply diagnostic validity.

## Model families and bounded search

| Family | Role | Candidate tuning dimensions |
|---|---|---|
| DummyClassifier | floor | prior / most_frequent |
| LogisticRegression | transparent baseline | C, penalty/solver-compatible options, class weights |
| DecisionTreeClassifier | interpretable tree | max_depth, min_samples_leaf |
| RandomForestClassifier | bagging ensemble | n_estimators, max_depth, min_samples_leaf, class_weight |
| HistGradientBoosting or similar | boosted tabular baseline | learning_rate, max_leaf_nodes, max_iter |
| SVM | margin classifier | linear versus RBF when feasible, C, gamma |
| MLP | neural-network benchmark | depth/width, learning rate, regularization, dropout if Keras, early stopping |

Predeclare time budgets / resources. For small datasets, prioritize repeated validation over giant grids.

## Feature transformations

Pima: `Glucose`, `BloodPressure`, `SkinThickness`, `Insulin`, `BMI` may use zero→missing based on domain validity; implement this **inside** a serializable sklearn transformer/pipeline shared by training and inference. Do not replace zero `Pregnancies` or `Age` by blanket rule. Impute using training statistics. Preserve feature names and schema.

CDC: explicit categorical/ordinal interpretation; don't assume all codes are continuous; record positive-class definition and source survey design limits.

Early Stage: encode symptom binaries/sex appropriately, inspect duplicates and sampling limitations.

## Reproducibility artifact contract

For each run save **non-identifying** `run_id`, UTC timestamp, code commit SHA, dataset ID/version/checksum (not raw path alone), library versions, split seed/indices fingerprint, pipeline parameters, fold metrics, holdout metrics when authorized, plots and notes. Store serialized models outside Git or in approved artifact storage with hash, model card and safe loader.

## Accept/reject evaluation

**Accept a scientific experiment** when procedure reproducible, source license resolved, train/test isolated, baselines measured, metrics correctly calculated, errors/limitations documented, and all selected parameters traceable.

**Do not accept** an experiment solely because it reaches a target accuracy, even 95%+; unusually high results should trigger duplicate/leakage checks, not celebration as clinical proof.
