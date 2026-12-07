"""English and Greek text for the dissertation tables and figures (WP11 part B).

Greek is a DRAFT until Alice approves it (docs/TRANSLATION_REVIEW.md, "Dissertation tables
and figures"). Terms follow that glossary and the app's Greek dictionary. Variable names
(Glucose, GenHlth, …), metric names (PR-AUC, ROC-AUC, F1, MASE) and model abbreviations
(CV, SHAP, MLP, SVM, CNN) stay in English on purpose, as in the app.

Greek numbers use a decimal comma and a dot for thousands; interval bounds are separated
by the Greek semicolon (·), so "0,433 [0,421· 0,445]" cannot be misread.
"""
from __future__ import annotations

LANGS = ("en", "el")


def number(x: float, digits: int, lang: str, signed: bool = False) -> str:
    text = f"{x:+,.{digits}f}" if signed else f"{x:,.{digits}f}"
    if lang == "el":
        text = text.replace(",", "\0").replace(".", ",").replace("\0", ".")
    return text


def integer(n: int, lang: str) -> str:
    return number(n, 0, lang)


def decimal_text(text: str, lang: str) -> str:
    """Decimal points inside free text such as BMI bands ('18.5-<25' → '18,5-<25')."""
    return text.replace(".", ",") if lang == "el" else text


def interval_sep(lang: str) -> str:
    return "· " if lang == "el" else ", "


EN_ND = "Research prototype; model scores, not clinical risk. Not for diagnosis."
EL_ND = "Ερευνητικό πρωτότυπο· βαθμολογίες μοντέλου, όχι κλινικός κίνδυνος. Όχι για διάγνωση."

TEXT: dict[str, dict] = {
    "en": {
        "dataset": {"cdc_binary": "CDC BRFSS 2015", "early_stage": "Early Stage", "pima": "Pima"},
        "role": {
            "cdc_binary": "primary evidence",
            "early_stage": "secondary evidence",
            "pima": "not confirmatory (test rows seen in Experiment 0)",
        },
        "panel": {
            "cdc_binary": "CDC BRFSS 2015 (primary)",
            "early_stage": "Early Stage (secondary)",
            "pima": "Pima (not confirmatory)",
        },
        "model": {
            "dummy": "Dummy (class prior)",
            "logreg": "Logistic regression",
            "tree": "Decision tree",
            "random_forest": "Random forest",
            "hist_gb": "Hist. gradient boosting",
            "svm": "SVM (RBF)",
            "mlp": "MLP",
            "resnet18": "ResNet-18 (fine-tuned)",
            "small_cnn": "Small CNN (from scratch)",
            "resnet18_frozen": "ResNet-18 (frozen features)",
            "naive": "Naive",
            "drift": "Drift",
            "snaive": "Seasonal naive",
            "ses": "Simple exp. smoothing",
            "holt_damped": "Holt (damped trend)",
            "lag_ridge": "Lagged ridge regression",
        },
        "policy": {"default": "Default rule", "max_f1": "Max F1", "recall_0.80": "Recall ≥ 0.80"},
        "country": {"GR": "Greece", "IT": "Italy", "PT": "Portugal", "MK": "North Macedonia"},
        "w": {
            "yes": "yes", "no": "no", "all": "all", "All": "All", "Age": "Age", "BMI": "BMI",
            "suppressed": "suppressed (n < 10)",
            "binary_task": "binary diabetes label", "derm_task": "7 dermoscopic classes",
            "derm_role": "development CV; final model tested once on ISIC 2018 (T10)",
            "derm_test": "{n} images (ISIC 2018)",
            "images": "{n} images",
            "grouped_dup": "yes (duplicate groups kept together)",
            "grouped_lesion": "yes (by lesion; {groups} lesions, {folds} folds)",
            "no_skill": "no skill", "fold": "fold", "mean": "mean",
            "perfect": "perfect calibration",
            "not_prob": "{model}: decision values,\nnot probabilities (not shown)",
            "suppressed_fig": "n < 10\nsuppressed",
            "same_as_naive": " (= naive)",
        },
        "axis": {
            "f1_x": "Test PR-AUC (95% CI)",
            "f2_x": "PR-AUC minus logistic regression",
            "f3_x": "Mean |SHAP| (log-odds scale)",
            "f4_x": "Mean predicted score (bin)", "f4_y": "Observed positive share",
            "f5_x": "Validation balanced accuracy (5 folds)",
            "f6_y": "Recall (mean ± SD over folds)",
            "f7_x": "BMI band (kg/m²)", "f7_y": "Positive label share, % (95% Wilson CI)",
            "f8_x": "Horizon (weeks)", "f8_y": "MASE (log scale)",
            "f9_x": "Predicted class", "f9_y": "True class", "f9_bar": "Share of the true class's test images",
        },
        "tables": {
            "T1": ("Datasets and frozen splits",
                   "Development/test sizes and test prevalence from the frozen splits recorded with each result. "
                   "Datasets are analysed separately and never combined or compared as equivalent tasks.",
                   ["Dataset", "Task", "Role", "Development", "Test", "Test prevalence", "Grouped split"]),
            "T2": ("Diabetes: one-time test results (D5)",
                   "Each model refit on development rows and scored once on the held-out test rows. "
                   "95% percentile bootstrap intervals (2000 resamples; cluster resampling over duplicate groups "
                   "for Early Stage). ★ = model selected by development CV (PR-AUC), chosen before the test. "
                   "CV PR-AUC is the development estimate used for that choice. Brier and ECE are for probability "
                   "scores only. Pima is not confirmatory (its test rows were seen in Experiment 0). " + EN_ND,
                   ["Dataset", "Model", "CV PR-AUC", "Test PR-AUC [95% CI]", "Test ROC-AUC [95% CI]",
                    "Brier [95% CI]", "ECE"]),
            "T3": ("Diabetes: paired differences against logistic regression (test)",
                   "Model minus logistic regression on the same bootstrap resamples (95% interval). "
                   "An interval containing 0 means the test set does not distinguish the two models; it does not "
                   "mean they are equivalent.",
                   ["Dataset", "Model", "Metric", "Difference vs logreg [95% CI]", "Interval excludes 0"]),
            "T4": ("Diabetes: decision rules for the CV-selected model (test)",
                   "Thresholds were chosen on out-of-fold development scores, then applied once to the test rows. "
                   "The recall ≥ 0.80 rule targets 0.80 on development data; test recall can differ, especially on "
                   "small test sets. " + EN_ND,
                   ["Dataset", "Model", "Rule", "Threshold", "Recall [95% CI]", "Specificity [95% CI]",
                    "Precision [95% CI]", "F1 [95% CI]"]),
            "T5": ("Diabetes: top {top} features by mean |Shapley value| (development rows)",
                   "Interventional Shapley values for the CV-selected model, on development rows only, on the "
                   "model's margin (log-odds) scale. 95% bootstrap interval over explained rows. Rank stability = "
                   "Spearman correlation of importances with a second sampling seed. These describe what the model "
                   "uses, not causes of disease.",
                   ["Dataset", "Model", "Rank", "Feature", "Mean |SHAP| [95% CI]", "Mean SHAP", "Rank stability"]),
            "T6": ("Dermatology: HAM10000 5-fold development cross-validation",
                   "Mean ± sample SD over the 5 validation folds of the frozen lesion-grouped split. Development "
                   "evidence for model choice, not a final test result; these numbers do not use the ISIC 2018 test set "
                   "(its one-time result for the final model is in T10). Means "
                   "are slightly optimistic: fold 0 also chose the learning rates, and each validation fold chose "
                   "its best epoch. Balanced accuracy was the predeclared selection metric. " + EN_ND,
                   ["Model", "LR", "Max epochs / patience", "Balanced acc.", "Macro-F1", "Macro AUROC (OvR)",
                    "Accuracy", "Best epoch per fold"]),
            "T7": ("Dermatology: per-class recall (5-fold development CV)",
                   "Mean ± sample SD over folds. Small classes (e.g. df, vasc, akiec) have few images per fold, so "
                   "their recall varies more between folds.",
                   ["Model"]),
            "T8": ("Diabetes label share by age and BMI band (development rows)",
                   "Unweighted sample proportions with 95% Wilson intervals, development rows only. Cells with "
                   "fewer than 10 rows are suppressed. Sample proportions, not population prevalence: none of "
                   "these samples is representative of a population.",
                   ["Dataset", "Grouping", "Band", "n", "Positive label share [95% CI]"]),
            "T9": ("COVID-19: rolling-origin forecast accuracy of WHO weekly reported cases",
                   "Target log(1 + weekly reported cases); h = forecast horizon in weeks; rolling origin, step 1 "
                   "week, at least 52 training weeks. MASE = absolute error divided by the mean absolute one-step "
                   "change in that origin's training data. ΔMAE = difference in MAE (log) from the naive forecast "
                   "at the same origins, with a 95% moving-block bootstrap interval (negative = better than "
                   "naive). Simple exponential smoothing selected α = 1 at every origin and therefore equals naive. "
                   "Forecasts of a reporting series, not of infections. Source: {citation}",
                   ["Country", "h (weeks)", "Model", "Origins", "MAE (log)", "MASE", "ΔMAE vs naive [95% CI]"]),
            "T10": ("Dermatology: one-time ISIC 2018 test result of the final model",
                   "The final model (decision #41: ResNet-18 fine-tuned, learning rate 0.0003, 11 epochs) was "
                   "refit on all {n_train} development images and scored once on the ISIC 2018 Task 3 test "
                   "images; nothing was selected or tuned on them. {excluded} has a label but no image in the "
                   "official archive and is excluded. 95% percentile bootstrap intervals ({n_boot} resamples of "
                   "lesions). CV balanced accuracy (mean ± SD over 5 folds, T6) is the development estimate. "
                   "Same-source external test set (same clinics plus one external source), not independent "
                   "external validation. " + EN_ND,
                   ["Model", "CV balanced acc.", "Test balanced acc. [95% CI]", "Macro-F1 [95% CI]",
                    "Macro AUROC (OvR) [95% CI]", "Accuracy [95% CI]", "Test images / lesions"]),
            "T11": ("Dermatology: per-class results on the ISIC 2018 test set",
                   "Recall (sensitivity) and precision (positive predictive value) of the final model per class, "
                   "with 95% lesion-bootstrap intervals. Precision depends on how common each class is in this "
                   "test set. Not a diagnostic accuracy claim.",
                   ["Class", "Test images", "Recall [95% CI]", "Precision [95% CI]"]),
        },
        "figures": {
            "F1": ("Diabetes: test PR-AUC by model (D5)",
                   "Points: PR-AUC on the held-out test rows; bars: 95% bootstrap interval. Orange-red: model "
                   "chosen by development CV before the test. Dashed line: no-skill level (test prevalence). "
                   "Axes differ between panels; the datasets are separate tasks and must not be compared."),
            "F2": ("Diabetes: PR-AUC difference against logistic regression (test)",
                   "Paired bootstrap differences (95% interval). An interval crossing 0 means the test set does "
                   "not distinguish the model from logistic regression."),
            "F3": ("Diabetes: top features of the CV-selected models",
                   "Mean absolute interventional Shapley value on development rows (95% bootstrap interval), "
                   "on the model's log-odds scale. Describes what the model uses, not causes of disease."),
            "F4": ("Diabetes: calibration on the test rows",
                   "Reliability diagram (10 equal-width bins; empty bins omitted; marker area ∝ test rows in "
                   "the bin) for logistic regression and the CV-selected model. Small test sets (Early Stage "
                   "104 rows, Pima 154) give noisy bins. Scores are model outputs, not clinical risk."),
            "F5": ("Dermatology: validation balanced accuracy per fold (HAM10000)",
                   "Each point is one validation fold of the lesion-grouped 5-fold CV; the bar is the mean. "
                   "Development evidence only; the ISIC 2018 test result is in T10."),
            "F6": ("Dermatology: per-class recall (5-fold CV)",
                   "Mean recall per diagnostic class with the SD over folds. Not a diagnostic accuracy claim."),
            "F7": ("Diabetes label share by BMI band (development rows)",
                   "Unweighted sample proportions with 95% Wilson intervals; cells under 10 rows suppressed. "
                   "Not population prevalence. Early Stage is not shown: it has no BMI variable."),
            "F8": ("COVID-19: forecast error by horizon (WHO weekly reported cases)",
                   "Mean absolute scaled error (MASE) of log(1 + weekly reported cases) by horizon, rolling "
                   "origin. MASE divides each error by the mean absolute one-step change in that origin's "
                   "training data, so the dashed line at 1 is the typical one-week change. Simple exponential "
                   "smoothing selected α = 1 (the top of its grid) at every origin, so it forecasts the last "
                   "observed value, which is the naive forecast; its line therefore lies on the naive line. Forecasts of a reporting series, not of infections. "
                   "Source: {citation}"),
            "F9": ("Dermatology: confusion matrix on the ISIC 2018 test set (final model)",
                   "Rows: true class; columns: predicted class. Each cell shows the share of the true class's "
                   "test images (and the count); the diagonal is recall (T11). Evaluated once; same-source "
                   "external test set. Not a diagnostic accuracy claim."),
        },
        "readme": {
            "title": "Dissertation tables and figures (WP11 part B)",
            "intro": (
                "Generated by `python -m thesis_report.build` (machine-learning/reporting) from the committed "
                "result records only: no dataset is read and no test row is rescored. Do not edit by hand; re-run "
                "the command.\n`MANIFEST.json` links every output to its source records (path, SHA-256, run id, "
                "commit).\n\nResearch prototype. Scores are model outputs, not clinical risk; nothing here is a "
                "diagnosis.\nDatasets are separate tasks: never compare their numbers with each other.\n"
                "Dermatology: T6–T7 and F5–F6 are development cross-validation; T10–T11 and F9 are the one-time "
                "ISIC 2018 test of the final model (decision #41)."),
            "other": "Ελληνική έκδοση: [el/README.md](el/README.md)",
            "tables": "Tables", "figures": "Figures", "sources": "Sources",
        },
    },
    "el": {
        "dataset": {"cdc_binary": "CDC BRFSS 2015", "early_stage": "Early Stage", "pima": "Pima"},
        "role": {
            "cdc_binary": "κύρια τεκμηρίωση",
            "early_stage": "δευτερεύουσα τεκμηρίωση",
            "pima": "όχι επιβεβαιωτικό (οι γραμμές ελέγχου χρησιμοποιήθηκαν στο Experiment 0)",
        },
        "panel": {
            "cdc_binary": "CDC BRFSS 2015 (κύρια)",
            "early_stage": "Early Stage (δευτερεύουσα)",
            "pima": "Pima (όχι επιβεβαιωτικό)",
        },
        "model": {
            "dummy": "Dummy (συχνότητα κλάσεων)",
            "logreg": "Λογιστική παλινδρόμηση",
            "tree": "Δέντρο απόφασης",
            "random_forest": "Τυχαίο δάσος",
            "hist_gb": "Ενίσχυση κλίσης (hist. GB)",
            "svm": "SVM (RBF)",
            "mlp": "Νευρωνικό δίκτυο (MLP)",
            "resnet18": "ResNet-18 (πλήρης προσαρμογή)",
            "small_cnn": "Μικρό CNN (από την αρχή)",
            "resnet18_frozen": "ResNet-18 (παγωμένα χαρακτηριστικά)",
            "naive": "Απλοϊκή",
            "drift": "Γραμμική τάση (drift)",
            "snaive": "Εποχική απλοϊκή",
            "ses": "Εκθετική εξομάλυνση",
            "holt_damped": "Αποσβεννύμενη τάση (Holt)",
            "lag_ridge": "Παλινδρόμηση ridge σε πρόσφατες μεταβολές",
        },
        "policy": {"default": "Προεπιλεγμένος κανόνας", "max_f1": "Μέγιστο F1", "recall_0.80": "Ευαισθησία ≥ 0,80"},
        "country": {"GR": "Ελλάδα", "IT": "Ιταλία", "PT": "Πορτογαλία", "MK": "Βόρεια Μακεδονία"},
        "w": {
            "yes": "ναι", "no": "όχι", "all": "όλα", "All": "Όλα", "Age": "Ηλικία", "BMI": "ΔΜΣ",
            "suppressed": "αποκρύπτεται (n < 10)",
            "binary_task": "δυαδική ετικέτα διαβήτη", "derm_task": "7 δερματοσκοπικές κλάσεις",
            "derm_role": "διασταυρούμενη επικύρωση ανάπτυξης· το τελικό μοντέλο ελέγχθηκε μία φορά στο ISIC 2018 (T10)",
            "derm_test": "{n} εικόνες (ISIC 2018)",
            "images": "{n} εικόνες",
            "grouped_dup": "ναι (οι ομάδες διπλότυπων μένουν μαζί)",
            "grouped_lesion": "ναι (ανά βλάβη· {groups} βλάβες, {folds} folds)",
            "no_skill": "χωρίς ικανότητα", "fold": "fold", "mean": "μέσος όρος",
            "perfect": "τέλεια βαθμονόμηση",
            "not_prob": "{model}: τιμές απόφασης,\nόχι πιθανότητες (δεν εμφανίζεται)",
            "suppressed_fig": "n < 10\nαποκρύπτεται",
            "same_as_naive": " (= απλοϊκή)",
        },
        "axis": {
            "f1_x": "PR-AUC ελέγχου (ΔΕ 95%)",
            "f2_x": "PR-AUC μείον λογιστική παλινδρόμηση",
            "f3_x": "Μέση |SHAP| (κλίμακα log-odds)",
            "f4_x": "Μέση βαθμολογία μοντέλου (ανά διάστημα)", "f4_y": "Παρατηρούμενο ποσοστό θετικών",
            "f5_x": "Ισορροπημένη ορθότητα επικύρωσης (5 folds)",
            "f6_y": "Ευαισθησία (μέσος ± ΤΑ στα folds)",
            "f7_x": "Ομάδα ΔΜΣ (kg/m²)", "f7_y": "Ποσοστό με θετική ετικέτα, %\n(ΔΕ Wilson 95%)",
            "f8_x": "Ορίζοντας (εβδομάδες)", "f8_y": "MASE (λογαριθμική κλίμακα)",
            "f9_x": "Προβλεπόμενη κλάση", "f9_y": "Πραγματική κλάση",
            "f9_bar": "Μερίδιο των εικόνων ελέγχου της πραγματικής κλάσης",
        },
        "tables": {
            "T1": ("Σύνολα δεδομένων και παγωμένοι διαχωρισμοί",
                   "Μεγέθη ανάπτυξης/ελέγχου και επιπολασμός στο σύνολο ελέγχου, από τους παγωμένους διαχωρισμούς "
                   "που καταγράφηκαν με κάθε αποτέλεσμα. Τα σύνολα δεδομένων αναλύονται χωριστά και δεν "
                   "συνδυάζονται ούτε συγκρίνονται ως ισοδύναμα προβλήματα.",
                   ["Σύνολο δεδομένων", "Πρόβλημα", "Ρόλος", "Ανάπτυξη", "Έλεγχος", "Επιπολασμός στον έλεγχο",
                    "Ομαδοποιημένος διαχωρισμός"]),
            "T2": ("Διαβήτης: αποτελέσματα της μίας και μοναδικής αξιολόγησης στο σύνολο ελέγχου (D5)",
                   "Κάθε μοντέλο εκπαιδεύτηκε ξανά στις γραμμές ανάπτυξης και αξιολογήθηκε μία φορά στις "
                   "απομονωμένες γραμμές ελέγχου. Διαστήματα εμπιστοσύνης 95% με bootstrap εκατοστημορίων (2000 "
                   "επαναδειγματοληψίες· επαναδειγματοληψία ανά ομάδα διπλότυπων για το Early Stage). ★ = το "
                   "μοντέλο που επιλέχθηκε με διασταυρούμενη επικύρωση (PR-AUC) πριν από τον έλεγχο. Το CV PR-AUC "
                   "είναι η εκτίμηση ανάπτυξης που χρησιμοποιήθηκε για αυτή την επιλογή. Τα Brier και ECE αφορούν "
                   "μόνο βαθμολογίες με μορφή πιθανότητας. Το Pima δεν είναι επιβεβαιωτικό (οι γραμμές ελέγχου του "
                   "είχαν χρησιμοποιηθεί στο Experiment 0). " + EL_ND,
                   ["Σύνολο δεδομένων", "Μοντέλο", "CV PR-AUC", "PR-AUC ελέγχου [ΔΕ 95%]",
                    "ROC-AUC ελέγχου [ΔΕ 95%]", "Brier [ΔΕ 95%]", "ECE"]),
            "T3": ("Διαβήτης: διαφορές ανά ζεύγη έναντι της λογιστικής παλινδρόμησης (έλεγχος)",
                   "Μοντέλο μείον λογιστική παλινδρόμηση στις ίδιες επαναδειγματοληψίες bootstrap (διάστημα 95%). "
                   "Αν το διάστημα περιέχει το 0, το σύνολο ελέγχου δεν ξεχωρίζει τα δύο μοντέλα· αυτό δεν σημαίνει "
                   "ότι είναι ισοδύναμα.",
                   ["Σύνολο δεδομένων", "Μοντέλο", "Μετρική", "Διαφορά από λογιστική παλινδρόμηση [ΔΕ 95%]",
                    "Το διάστημα αποκλείει το 0"]),
            "T4": ("Διαβήτης: κανόνες απόφασης για το μοντέλο που επιλέχθηκε με CV (έλεγχος)",
                   "Τα κατώφλια επιλέχθηκαν σε βαθμολογίες ανάπτυξης εκτός fold (out-of-fold) και εφαρμόστηκαν μία "
                   "φορά στις γραμμές ελέγχου. Ο κανόνας ευαισθησία ≥ 0,80 στοχεύει στο 0,80 στα δεδομένα ανάπτυξης· "
                   "η ευαισθησία στον έλεγχο μπορεί να διαφέρει, ιδίως σε μικρά σύνολα ελέγχου. " + EL_ND,
                   ["Σύνολο δεδομένων", "Μοντέλο", "Κανόνας", "Κατώφλι", "Ευαισθησία [ΔΕ 95%]",
                    "Ειδικότητα [ΔΕ 95%]", "Θετική προγνωστική αξία [ΔΕ 95%]", "F1 [ΔΕ 95%]"]),
            "T5": ("Διαβήτης: οι {top} σημαντικότερες μεταβλητές κατά μέση |τιμή Shapley| (γραμμές ανάπτυξης)",
                   "Παρεμβατικές (interventional) τιμές Shapley για το μοντέλο που επιλέχθηκε με CV, μόνο στις "
                   "γραμμές ανάπτυξης, στην κλίμακα περιθωρίου (log-odds) του μοντέλου. Διάστημα 95% με bootstrap "
                   "στις γραμμές που επεξηγήθηκαν. Σταθερότητα κατάταξης = συσχέτιση Spearman των σημαντικοτήτων με "
                   "δεύτερο seed δειγματοληψίας. Περιγράφουν τι χρησιμοποιεί το μοντέλο, όχι αιτίες νόσου.",
                   ["Σύνολο δεδομένων", "Μοντέλο", "Θέση", "Μεταβλητή", "Μέση |SHAP| [ΔΕ 95%]", "Μέση SHAP",
                    "Σταθερότητα κατάταξης"]),
            "T6": ("Δερματολογία: διασταυρούμενη επικύρωση 5 folds στο HAM10000 (ανάπτυξη)",
                   "Μέσος όρος ± δειγματική τυπική απόκλιση στα 5 folds επικύρωσης του παγωμένου διαχωρισμού ανά "
                   "βλάβη. Τεκμηρίωση ανάπτυξης για την επιλογή μοντέλου, όχι τελικό αποτέλεσμα ελέγχου· τα νούμερα "
                   "αυτά δεν χρησιμοποιούν το σύνολο ελέγχου ISIC 2018 (το εφάπαξ αποτέλεσμα του τελικού μοντέλου "
                   "είναι στον T10). Οι μέσοι όροι είναι ελαφρώς αισιόδοξοι: το fold 0 "
                   "επέλεξε και τους ρυθμούς μάθησης, και κάθε fold επικύρωσης επέλεξε την καλύτερη εποχή του. Η "
                   "ισορροπημένη ορθότητα ήταν η προκαθορισμένη μετρική επιλογής. " + EL_ND,
                   ["Μοντέλο", "Ρυθμός μάθησης", "Μέγ. εποχές / υπομονή", "Ισορροπημένη ορθότητα", "Macro-F1",
                    "Macro AUROC (OvR)", "Ορθότητα", "Καλύτερη εποχή ανά fold"]),
            "T7": ("Δερματολογία: ευαισθησία ανά κλάση (διασταυρούμενη επικύρωση 5 folds)",
                   "Μέσος όρος ± δειγματική τυπική απόκλιση στα folds. Οι μικρές κλάσεις (π.χ. df, vasc, akiec) "
                   "έχουν λίγες εικόνες ανά fold, οπότε η ευαισθησία τους διαφέρει περισσότερο από fold σε fold.",
                   ["Μοντέλο"]),
            "T8": ("Ποσοστό με θετική ετικέτα διαβήτη ανά ομάδα ηλικίας και ΔΜΣ (γραμμές ανάπτυξης)",
                   "Μη σταθμισμένα δειγματικά ποσοστά με διαστήματα Wilson 95%, μόνο στις γραμμές ανάπτυξης. Κελιά "
                   "με λιγότερες από 10 γραμμές αποκρύπτονται. Είναι ποσοστά δείγματος, όχι επιπολασμός πληθυσμού: "
                   "κανένα από αυτά τα δείγματα δεν είναι αντιπροσωπευτικό ενός πληθυσμού.",
                   ["Σύνολο δεδομένων", "Ομαδοποίηση", "Ομάδα", "n", "Ποσοστό με θετική ετικέτα [ΔΕ 95%]"]),
            "T9": ("COVID-19: ακρίβεια προβλέψεων κυλιόμενης αφετηρίας για τα εβδομαδιαία δηλωμένα κρούσματα του ΠΟΥ",
                   "Στόχος log(1 + εβδομαδιαία δηλωμένα κρούσματα)· h = ορίζοντας πρόβλεψης σε εβδομάδες· "
                   "κυλιόμενη αφετηρία, βήμα 1 εβδομάδας, τουλάχιστον 52 εβδομάδες εκπαίδευσης. MASE = απόλυτο "
                   "σφάλμα διαιρεμένο με τη μέση απόλυτη μεταβολή μίας εβδομάδας στα δεδομένα εκπαίδευσης της "
                   "αντίστοιχης αφετηρίας. ΔMAE = διαφορά του MAE (log) από την απλοϊκή πρόβλεψη στις ίδιες "
                   "αφετηρίες, με διάστημα 95% από bootstrap κινούμενων μπλοκ (αρνητικό = καλύτερο από την "
                   "απλοϊκή). Η εκθετική εξομάλυνση επέλεξε α = 1 σε κάθε αφετηρία και επομένως ταυτίζεται με την "
                   "απλοϊκή. Προβλέψεις μιας σειράς δηλώσεων, όχι λοιμώξεων. Πηγή: {citation}",
                   ["Χώρα", "h (εβδομάδες)", "Μοντέλο", "Αφετηρίες", "MAE (log)", "MASE",
                    "ΔMAE έναντι απλοϊκής [ΔΕ 95%]"]),
            "T10": ("Δερματολογία: εφάπαξ αποτέλεσμα του τελικού μοντέλου στο σύνολο ελέγχου ISIC 2018",
                   "Το τελικό μοντέλο (απόφαση #41: ResNet-18 με πλήρη προσαρμογή, ρυθμός μάθησης 0,0003, 11 "
                   "εποχές) εκπαιδεύτηκε ξανά σε όλες τις {n_train} εικόνες ανάπτυξης και αξιολογήθηκε μία φορά "
                   "στις εικόνες ελέγχου του ISIC 2018 Task 3· τίποτα δεν επιλέχθηκε ή ρυθμίστηκε με βάση αυτές. "
                   "Η {excluded} έχει ετικέτα αλλά όχι εικόνα στο επίσημο αρχείο και εξαιρείται. Διαστήματα 95% "
                   "με bootstrap εκατοστημορίων ({n_boot} επαναδειγματοληψίες βλαβών). Η ισορροπημένη ορθότητα "
                   "CV (μέσος όρος ± ΤΑ στα 5 folds, T6) είναι η εκτίμηση ανάπτυξης. Εξωτερικό σύνολο ελέγχου "
                   "από την ίδια πηγή (ίδιες κλινικές και μία εξωτερική πηγή), όχι ανεξάρτητη εξωτερική "
                   "επικύρωση. " + EL_ND,
                   ["Μοντέλο", "Ισορροπημένη ορθότητα (CV)", "Ισορροπημένη ορθότητα ελέγχου [ΔΕ 95%]",
                    "Macro-F1 [ΔΕ 95%]", "Macro AUROC (OvR) [ΔΕ 95%]", "Ορθότητα [ΔΕ 95%]",
                    "Εικόνες / βλάβες ελέγχου"]),
            "T11": ("Δερματολογία: αποτελέσματα ανά κλάση στο σύνολο ελέγχου ISIC 2018",
                   "Ευαισθησία (recall) και θετική προγνωστική αξία (precision) του τελικού μοντέλου ανά κλάση, "
                   "με διαστήματα 95% από bootstrap βλαβών. Η θετική προγνωστική αξία εξαρτάται από το πόσο "
                   "συχνή είναι κάθε κλάση σε αυτό το σύνολο ελέγχου. Δεν αποτελεί ισχυρισμό διαγνωστικής "
                   "ακρίβειας.",
                   ["Κλάση", "Εικόνες ελέγχου", "Ευαισθησία [ΔΕ 95%]", "Θετική προγνωστική αξία [ΔΕ 95%]"]),
        },
        "figures": {
            "F1": ("Διαβήτης: PR-AUC ελέγχου ανά μοντέλο (D5)",
                   "Σημεία: PR-AUC στις απομονωμένες γραμμές ελέγχου· γραμμές: διάστημα bootstrap 95%. "
                   "Πορτοκαλοκόκκινο: το μοντέλο που επιλέχθηκε με διασταυρούμενη επικύρωση πριν από τον έλεγχο. "
                   "Διακεκομμένη γραμμή: επίπεδο χωρίς ικανότητα (επιπολασμός στον έλεγχο). Οι άξονες διαφέρουν "
                   "ανάμεσα στα πάνελ· τα σύνολα δεδομένων είναι χωριστά προβλήματα και δεν πρέπει να συγκρίνονται."),
            "F2": ("Διαβήτης: διαφορά PR-AUC από τη λογιστική παλινδρόμηση (έλεγχος)",
                   "Διαφορές ανά ζεύγη με bootstrap (διάστημα 95%). Αν το διάστημα περνά από το 0, το σύνολο "
                   "ελέγχου δεν ξεχωρίζει το μοντέλο από τη λογιστική παλινδρόμηση."),
            "F3": ("Διαβήτης: οι σημαντικότερες μεταβλητές των μοντέλων που επιλέχθηκαν με CV",
                   "Μέση απόλυτη παρεμβατική τιμή Shapley στις γραμμές ανάπτυξης (διάστημα bootstrap 95%), στην "
                   "κλίμακα log-odds του μοντέλου. Περιγράφει τι χρησιμοποιεί το μοντέλο, όχι αιτίες νόσου."),
            "F4": ("Διαβήτης: βαθμονόμηση στις γραμμές ελέγχου",
                   "Διάγραμμα αξιοπιστίας (10 ισομήκη διαστήματα· τα κενά παραλείπονται· εμβαδόν σημείου ανάλογο "
                   "των γραμμών ελέγχου στο διάστημα) για τη λογιστική παλινδρόμηση και το μοντέλο που επιλέχθηκε "
                   "με CV. Τα μικρά σύνολα ελέγχου (Early Stage 104 γραμμές, Pima 154) δίνουν θορυβώδη "
                   "διαστήματα. Οι βαθμολογίες είναι έξοδοι μοντέλου, όχι κλινικός κίνδυνος."),
            "F5": ("Δερματολογία: ισορροπημένη ορθότητα επικύρωσης ανά fold (HAM10000)",
                   "Κάθε σημείο είναι ένα fold επικύρωσης της διασταυρούμενης επικύρωσης 5 folds ανά βλάβη· η "
                   "μπάρα είναι ο μέσος όρος. Μόνο τεκμηρίωση ανάπτυξης· το αποτέλεσμα στο σύνολο ελέγχου ISIC 2018 "
                   "είναι στον T10."),
            "F6": ("Δερματολογία: ευαισθησία ανά κλάση (διασταυρούμενη επικύρωση 5 folds)",
                   "Μέση ευαισθησία (recall) ανά διαγνωστική κλάση με την τυπική απόκλιση στα folds. Δεν αποτελεί "
                   "ισχυρισμό διαγνωστικής ακρίβειας."),
            "F7": ("Ποσοστό με θετική ετικέτα διαβήτη ανά ομάδα ΔΜΣ (γραμμές ανάπτυξης)",
                   "Μη σταθμισμένα δειγματικά ποσοστά με διαστήματα Wilson 95%· κελιά κάτω από 10 γραμμές "
                   "αποκρύπτονται. Όχι επιπολασμός πληθυσμού. Το Early Stage δεν εμφανίζεται: δεν έχει μεταβλητή "
                   "ΔΜΣ."),
            "F8": ("COVID-19: σφάλμα πρόβλεψης ανά ορίζοντα (εβδομαδιαία δηλωμένα κρούσματα ΠΟΥ)",
                   "Μέσο απόλυτο κλιμακωμένο σφάλμα (MASE) του log(1 + εβδομαδιαία δηλωμένα κρούσματα) ανά "
                   "ορίζοντα, με κυλιόμενη αφετηρία. Το MASE διαιρεί κάθε σφάλμα με τη μέση απόλυτη μεταβολή μίας "
                   "εβδομάδας στα δεδομένα εκπαίδευσης της αφετηρίας, οπότε η διακεκομμένη γραμμή στο 1 είναι η "
                   "τυπική εβδομαδιαία μεταβολή. Η εκθετική εξομάλυνση επέλεξε α = 1 (το ανώτατο όριο του πλέγματός "
                   "της) σε κάθε αφετηρία, οπότε προβλέπει την τελευταία παρατηρημένη τιμή, δηλαδή την απλοϊκή "
                   "πρόβλεψη· γι' αυτό η γραμμή της συμπίπτει με την απλοϊκή. Προβλέψεις μιας σειράς δηλώσεων, όχι λοιμώξεων. Πηγή: {citation}"),
            "F9": ("Δερματολογία: πίνακας σύγχυσης στο σύνολο ελέγχου ISIC 2018 (τελικό μοντέλο)",
                   "Γραμμές: πραγματική κλάση· στήλες: προβλεπόμενη κλάση. Κάθε κελί δείχνει το μερίδιο των "
                   "εικόνων ελέγχου της πραγματικής κλάσης (και το πλήθος)· η διαγώνιος είναι η ευαισθησία (T11). "
                   "Αξιολογήθηκε μία φορά· εξωτερικό σύνολο ελέγχου από την ίδια πηγή. Δεν αποτελεί ισχυρισμό "
                   "διαγνωστικής ακρίβειας."),
        },
        "readme": {
            "title": "Πίνακες και διαγράμματα της πτυχιακής (WP11, μέρος B)",
            "intro": (
                "Δημιουργούνται με την εντολή `python -m thesis_report.build` (machine-learning/reporting) μόνο "
                "από τις αποθηκευμένες εγγραφές αποτελεσμάτων: δεν διαβάζεται κανένα σύνολο δεδομένων και καμία "
                "γραμμή ελέγχου δεν αξιολογείται ξανά. Μην τα επεξεργάζεστε με το χέρι· τρέξτε ξανά την εντολή.\n"
                "Το `../MANIFEST.json` συνδέει κάθε αρχείο με τις εγγραφές από τις οποίες προέρχεται (διαδρομή, "
                "SHA-256, run id, commit).\n\n**ΠΡΟΣΧΕΔΙΟ μετάφρασης:** οι ελληνικοί όροι περιμένουν έγκριση "
                "(`docs/TRANSLATION_REVIEW.md`).\n\nΕρευνητικό πρωτότυπο. Οι βαθμολογίες είναι έξοδοι μοντέλου, "
                "όχι κλινικός κίνδυνος· τίποτα εδώ δεν είναι διάγνωση.\nΤα σύνολα δεδομένων είναι χωριστά "
                "προβλήματα: μη συγκρίνετε τα νούμερά τους μεταξύ τους.\nΔερματολογία: οι T6–T7 και τα F5–F6 είναι "
                "διασταυρούμενη επικύρωση ανάπτυξης· οι T10–T11 και το F9 είναι ο εφάπαξ έλεγχος του τελικού "
                "μοντέλου στο ISIC 2018 (απόφαση #41)."),
            "other": "English version: [../README.md](../README.md)",
            "tables": "Πίνακες", "figures": "Διαγράμματα", "sources": "Πηγές",
        },
    },
}


def t(lang: str) -> dict:
    return TEXT[lang]
