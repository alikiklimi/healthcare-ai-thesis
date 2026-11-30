# Decision memo: freezing the diabetes experimental protocol

**Project:** Healthcare System: Εκτίμηση Ασθενειών με Βαθιά Μηχανική Μάθηση (BSc dissertation, Alice)
**Date:** 2026-12-01
**Status:** DRAFT for discussion with the supervisor. Nothing here is approved yet.
**Greek version:** `DECISION_MEMO_D1.el.md` (this English version is the reference).
**Purpose:** Agree the decisions below before the one-time final test evaluation (milestone D5). After that evaluation, the protocol can't change without the results being relabelled as exploratory.

> This is a non-diagnostic research prototype. All figures below come from cross-validation on development data and are provisional. **No held-out test rows have been scored.** Model outputs are model scores, not clinical risk.

---

## 1. Where the work stands

- Three diabetes datasets are benchmarked **separately**: Pima, Early Stage (UCI) and CDC BRFSS 2015 (Kaggle derivative). They have different variables, populations and targets, so their scores are not compared as one task.
- For each dataset, about 20% of rows were set aside as a final test set with a fixed seed (`20261130`). These rows have not been used by any model.
- Seven model families have been run on the remaining development rows, using nested cross-validation: a dummy baseline, logistic regression, a decision tree, random forest, histogram gradient boosting, SVM and an MLP (multilayer perceptron, a simple neural network).
- **Preprocessing and threshold choices are learned from training folds only.** That covers imputation, scaling and decision-threshold selection.
- The original Pima logistic-regression proof of concept is kept as **Experiment 0**. It is historical, and its scores are not reused as results.
- Code, frozen split files and full results are in the repository under `machine-learning/diabetes/` (merged PR #14). Every run records the code commit, library versions and dataset checksums.

### Headline development-CV evidence (mean ± SD over outer folds)

| Dataset (dev rows, positive rate) | Best PR-AUC (dummy baseline) | Specificity when recall ≈ 0.80 | Note |
|---|---|---|---|
| Pima (614, 0.35) | 0.73 ± 0.07, logistic regression (0.35) | 0.65–0.75 across models | Small sample; wide fold variation |
| Early Stage (416, 0.62) | 0.99 ± 0.01, SVM (0.62) | 0.95–0.98 for the four strongest models | Heavy duplication (251 unique of 520 rows), so group-aware splits are used. High scores call for caution. |
| CDC binary (202,944, 0.14) | 0.43 ± 0.004, gradient boosting (0.14) | 0.69–0.70 for all learned models | Models are practically equivalent; self-reported survey label |

At the default 0.5 threshold, the CDC SVM, logistic regression, random forest and MLP found only 7–15% of positive cases. The tree and gradient-boosting models swung widely between folds (recall SD ≈ 0.35). That is why the threshold-policy decision (D4 below) matters.

---

## 2. Decisions requested

Each item lists the options, the engineering recommendation and what changes if a different option is chosen. Decision numbers refer to `docs/claude/DECISIONS.md`.

### D1. CDC target variable *(open)*

| Option | Meaning | Consideration |
|---|---|---|
| **A. `Diabetes_binary`** (recommended) | Diabetes vs. everyone else; prediabetes counts as **negative** | Already benchmarked. The definition must be stated clearly in the dissertation. |
| B. `Diabetes_012` (3-class) | No diabetes / prediabetes / diabetes | Prediabetes is only 4,631 of 253,680 rows (1.8%), so per-class results would be weak. Needs multiclass metrics and a new benchmark run (~30 min). |
| C. Derived binary | Prediabetes + diabetes vs. neither | Clinically intuitive "any dysglycaemia" target. It must be derived from `Diabetes_012`, documented and re-run. |

*Recommendation:* A as the primary task. Optionally, C as a clearly labelled sensitivity analysis.

### D2. Model-selection metric (#9) *(proposed)*

*Recommendation:* select hyperparameters by cross-validated **PR-AUC**, which suits imbalanced data (CDC is 14% positive). Recall, specificity, ROC-AUC, F1, balanced accuracy and Brier score are always reported alongside it.
*Alternative:* ROC-AUC, or recall at a fixed specificity. Either requires a re-run.

### D3. Splits and cross-validation (#7, #8, #9) *(proposed)*

- One fixed, stratified ~20% final test set per dataset (seed `20261130`). The split files make this verifiable.
- Identical feature rows are grouped so copies never fall on both sides of a split. This applies to Early Stage. It is **not** applied to CDC, where 1,566 duplicate feature patterns carry conflicting labels, so the duplicates look like distinct respondents.
- **Nested CV:**
  - Pima and Early Stage: outer 5-fold × 3 repeats, inner 3-fold.
  - CDC: outer 5-fold × 1 repeat, inner 2-fold, to bound compute.

### D4. Decision-threshold policies (#12) *(proposed)*

Report two predeclared policies, both chosen on training-fold predictions only:

- `max_f1`: the threshold that maximises F1.
- `recall_0.80`: the highest threshold that catches at least 80% of positives.

The **0.80 target is illustrative, not a clinical requirement**. The supervisor may prefer a different target, or a specificity constraint instead. Changing it is cheap, but must happen before D5.

### D5. Model families (#10, #11) *(proposed; needs attention given the dissertation title)*

- For CDC, use a linear SVM instead of an RBF-kernel SVM, plus lighter random-forest and MLP grids. An RBF SVM is computationally infeasible at about 200,000 rows.
- **The neural network is currently scikit-learn's `MLPClassifier`**, a small fully connected network with early stopping. The title promises *deep* machine learning. Please confirm one of two options:
  - this MLP, together with the planned CNN transfer learning for dermatology, satisfies that;
  - or a Keras/PyTorch tabular network should be added. That means a new dependency and more work.

### D6. Probability calibration (#13) *(proposed)*

*Recommendation:* **do not recalibrate** for the benchmark.

- Thresholds are already chosen on each model's own score scale, so recalibration wouldn't change the threshold results.
- On CDC, logistic regression, random forest and MLP are already well calibrated (expected calibration error 0.006–0.013).
- Tree and gradient-boosting models are not (≈ 0.10), because of class re-weighting. The app will present outputs as "model scores", never as risk percentages.

### D7. Pima test-set limitation *(open)*

The full Pima dataset was seen during Experiment 0, so the new Pima test set cannot be called untouched.

*Recommendation:* report Pima final-test results with this limitation stated explicitly, and give more weight to the CDC and Early Stage results as the primary evidence.

### D8. CDC source and licence (#3) *(pending verification)*

The CDC file is the Kaggle derivative by Alex Teboul, not UCI dataset 891. Its licence and the underlying CDC terms still need to be checked and cited before submission.

---

## 3. What happens after sign-off (D5 milestone)

1. Record the approved choices in `DECISIONS.md` and freeze the protocol (code commit tagged).
2. For each dataset and the agreed model set, refit on all development rows using the CV-selected configuration and threshold.
3. **Evaluate each test set exactly once.** Report the metrics with 95% bootstrap confidence intervals, confusion matrices and failure cases. The bootstrap step is still to be implemented.
4. Then SHAP explanations, model cards and app integration.

Any change after step 3 makes the affected results exploratory, and they must be labelled as such.

---

## 4. Sign-off

| Decision | Agreed option | Supervisor comment | Date |
|---|---|---|---|
| D1 CDC target | | | |
| D2 Selection metric | | | |
| D3 Splits / CV | | | |
| D4 Threshold policies and target | | | |
| D5 Model families / "deep" requirement | | | |
| D6 Calibration | | | |
| D7 Pima limitation | | | |
| D8 CDC source / licence | | | |

*Engineering support for this project was provided with AI assistance (Claude Code). This is disclosed in accordance with university policy. Alice owns all research decisions and conclusions.*
