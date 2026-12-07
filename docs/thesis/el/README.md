# Πίνακες και διαγράμματα της πτυχιακής (WP11, μέρος B)

Δημιουργούνται με την εντολή `python -m thesis_report.build` (machine-learning/reporting) μόνο από τις αποθηκευμένες εγγραφές αποτελεσμάτων: δεν διαβάζεται κανένα σύνολο δεδομένων και καμία γραμμή ελέγχου δεν αξιολογείται ξανά. Μην τα επεξεργάζεστε με το χέρι· τρέξτε ξανά την εντολή.
Το `../MANIFEST.json` συνδέει κάθε αρχείο με τις εγγραφές από τις οποίες προέρχεται (διαδρομή, SHA-256, run id, commit).

**ΠΡΟΣΧΕΔΙΟ μετάφρασης:** οι ελληνικοί όροι περιμένουν έγκριση (`docs/TRANSLATION_REVIEW.md`).

Ερευνητικό πρωτότυπο. Οι βαθμολογίες είναι έξοδοι μοντέλου, όχι κλινικός κίνδυνος· τίποτα εδώ δεν είναι διάγνωση.
Τα σύνολα δεδομένων είναι χωριστά προβλήματα: μη συγκρίνετε τα νούμερά τους μεταξύ τους.
Δερματολογία: οι T6–T7 και τα F5–F6 είναι διασταυρούμενη επικύρωση ανάπτυξης· οι T10–T11 και το F9 είναι ο εφάπαξ έλεγχος του τελικού μοντέλου στο ISIC 2018 (απόφαση #41).

English version: [../README.md](../README.md)

## Πίνακες

### T1. Σύνολα δεδομένων και παγωμένοι διαχωρισμοί

[Markdown](tables/T1_datasets.md) · [CSV](tables/T1_datasets.csv)

Μεγέθη ανάπτυξης/ελέγχου και επιπολασμός στο σύνολο ελέγχου, από τους παγωμένους διαχωρισμούς που καταγράφηκαν με κάθε αποτέλεσμα. Τα σύνολα δεδομένων αναλύονται χωριστά και δεν συνδυάζονται ούτε συγκρίνονται ως ισοδύναμα προβλήματα.

Πηγές: `machine-learning/diabetes/results/cdc_binary/final_test_seed20261130.json`, `machine-learning/diabetes/results/early_stage/final_test_seed20261130.json`, `machine-learning/diabetes/results/pima/final_test_seed20261130.json`, `machine-learning/dermatology/results/ham10000/split_seed20261201.json`, `machine-learning/dermatology/results/ham10000/holdout_isic2018.json`

### T2. Διαβήτης: αποτελέσματα της μίας και μοναδικής αξιολόγησης στο σύνολο ελέγχου (D5)

[Markdown](tables/T2_d5_test_results.md) · [CSV](tables/T2_d5_test_results.csv)

Κάθε μοντέλο εκπαιδεύτηκε ξανά στις γραμμές ανάπτυξης και αξιολογήθηκε μία φορά στις απομονωμένες γραμμές ελέγχου. Διαστήματα εμπιστοσύνης 95% με bootstrap εκατοστημορίων (2000 επαναδειγματοληψίες· επαναδειγματοληψία ανά ομάδα διπλότυπων για το Early Stage). ★ = το μοντέλο που επιλέχθηκε με διασταυρούμενη επικύρωση (PR-AUC) πριν από τον έλεγχο. Το CV PR-AUC είναι η εκτίμηση ανάπτυξης που χρησιμοποιήθηκε για αυτή την επιλογή. Τα Brier και ECE αφορούν μόνο βαθμολογίες με μορφή πιθανότητας. Το Pima δεν είναι επιβεβαιωτικό (οι γραμμές ελέγχου του είχαν χρησιμοποιηθεί στο Experiment 0). Ερευνητικό πρωτότυπο· βαθμολογίες μοντέλου, όχι κλινικός κίνδυνος. Όχι για διάγνωση.

Πηγές: `machine-learning/diabetes/results/cdc_binary/final_test_seed20261130.json`, `machine-learning/diabetes/results/early_stage/final_test_seed20261130.json`, `machine-learning/diabetes/results/pima/final_test_seed20261130.json`

### T3. Διαβήτης: διαφορές ανά ζεύγη έναντι της λογιστικής παλινδρόμησης (έλεγχος)

[Markdown](tables/T3_paired_vs_logreg.md) · [CSV](tables/T3_paired_vs_logreg.csv)

Μοντέλο μείον λογιστική παλινδρόμηση στις ίδιες επαναδειγματοληψίες bootstrap (διάστημα 95%). Αν το διάστημα περιέχει το 0, το σύνολο ελέγχου δεν ξεχωρίζει τα δύο μοντέλα· αυτό δεν σημαίνει ότι είναι ισοδύναμα.

Πηγές: `machine-learning/diabetes/results/cdc_binary/final_test_seed20261130.json`, `machine-learning/diabetes/results/early_stage/final_test_seed20261130.json`, `machine-learning/diabetes/results/pima/final_test_seed20261130.json`

### T4. Διαβήτης: κανόνες απόφασης για το μοντέλο που επιλέχθηκε με CV (έλεγχος)

[Markdown](tables/T4_threshold_policies.md) · [CSV](tables/T4_threshold_policies.csv)

Τα κατώφλια επιλέχθηκαν σε βαθμολογίες ανάπτυξης εκτός fold (out-of-fold) και εφαρμόστηκαν μία φορά στις γραμμές ελέγχου. Ο κανόνας ευαισθησία ≥ 0,80 στοχεύει στο 0,80 στα δεδομένα ανάπτυξης· η ευαισθησία στον έλεγχο μπορεί να διαφέρει, ιδίως σε μικρά σύνολα ελέγχου. Ερευνητικό πρωτότυπο· βαθμολογίες μοντέλου, όχι κλινικός κίνδυνος. Όχι για διάγνωση.

Πηγές: `machine-learning/diabetes/results/cdc_binary/final_test_seed20261130.json`, `machine-learning/diabetes/results/early_stage/final_test_seed20261130.json`, `machine-learning/diabetes/results/pima/final_test_seed20261130.json`

### T5. Διαβήτης: οι 10 σημαντικότερες μεταβλητές κατά μέση |τιμή Shapley| (γραμμές ανάπτυξης)

[Markdown](tables/T5_shap_top_features.md) · [CSV](tables/T5_shap_top_features.csv)

Παρεμβατικές (interventional) τιμές Shapley για το μοντέλο που επιλέχθηκε με CV, μόνο στις γραμμές ανάπτυξης, στην κλίμακα περιθωρίου (log-odds) του μοντέλου. Διάστημα 95% με bootstrap στις γραμμές που επεξηγήθηκαν. Σταθερότητα κατάταξης = συσχέτιση Spearman των σημαντικοτήτων με δεύτερο seed δειγματοληψίας. Περιγράφουν τι χρησιμοποιεί το μοντέλο, όχι αιτίες νόσου.

Πηγές: `machine-learning/diabetes/results/cdc_binary/shap_dev_seed20261130.json`, `machine-learning/diabetes/results/early_stage/shap_dev_seed20261130.json`, `machine-learning/diabetes/results/pima/shap_dev_seed20261130.json`

### T6. Δερματολογία: διασταυρούμενη επικύρωση 5 folds στο HAM10000 (ανάπτυξη)

[Markdown](tables/T6_derm_cv.md) · [CSV](tables/T6_derm_cv.csv)

Μέσος όρος ± δειγματική τυπική απόκλιση στα 5 folds επικύρωσης του παγωμένου διαχωρισμού ανά βλάβη. Τεκμηρίωση ανάπτυξης για την επιλογή μοντέλου, όχι τελικό αποτέλεσμα ελέγχου· τα νούμερα αυτά δεν χρησιμοποιούν το σύνολο ελέγχου ISIC 2018 (το εφάπαξ αποτέλεσμα του τελικού μοντέλου είναι στον T10). Οι μέσοι όροι είναι ελαφρώς αισιόδοξοι: το fold 0 επέλεξε και τους ρυθμούς μάθησης, και κάθε fold επικύρωσης επέλεξε την καλύτερη εποχή του. Η ισορροπημένη ορθότητα ήταν η προκαθορισμένη μετρική επιλογής. Ερευνητικό πρωτότυπο· βαθμολογίες μοντέλου, όχι κλινικός κίνδυνος. Όχι για διάγνωση.

Πηγές: `machine-learning/dermatology/results/ham10000/cv_summary.json`

### T7. Δερματολογία: ευαισθησία ανά κλάση (διασταυρούμενη επικύρωση 5 folds)

[Markdown](tables/T7_derm_class_recall.md) · [CSV](tables/T7_derm_class_recall.csv)

Μέσος όρος ± δειγματική τυπική απόκλιση στα folds. Οι μικρές κλάσεις (π.χ. df, vasc, akiec) έχουν λίγες εικόνες ανά fold, οπότε η ευαισθησία τους διαφέρει περισσότερο από fold σε fold.

Πηγές: `machine-learning/dermatology/results/ham10000/cv_summary.json`

### T8. Ποσοστό με θετική ετικέτα διαβήτη ανά ομάδα ηλικίας και ΔΜΣ (γραμμές ανάπτυξης)

[Markdown](tables/T8_age_bmi_prevalence.md) · [CSV](tables/T8_age_bmi_prevalence.csv)

Μη σταθμισμένα δειγματικά ποσοστά με διαστήματα Wilson 95%, μόνο στις γραμμές ανάπτυξης. Κελιά με λιγότερες από 10 γραμμές αποκρύπτονται. Είναι ποσοστά δείγματος, όχι επιπολασμός πληθυσμού: κανένα από αυτά τα δείγματα δεν είναι αντιπροσωπευτικό ενός πληθυσμού.

Πηγές: `machine-learning/diabetes/results/cdc_binary/descriptive_dev_seed20261130.json`, `machine-learning/diabetes/results/early_stage/descriptive_dev_seed20261130.json`, `machine-learning/diabetes/results/pima/descriptive_dev_seed20261130.json`

### T9. COVID-19: ακρίβεια προβλέψεων κυλιόμενης αφετηρίας για τα εβδομαδιαία δηλωμένα κρούσματα του ΠΟΥ

[Markdown](tables/T9_covid_forecasts.md) · [CSV](tables/T9_covid_forecasts.csv)

Στόχος log(1 + εβδομαδιαία δηλωμένα κρούσματα)· h = ορίζοντας πρόβλεψης σε εβδομάδες· κυλιόμενη αφετηρία, βήμα 1 εβδομάδας, τουλάχιστον 52 εβδομάδες εκπαίδευσης. MASE = απόλυτο σφάλμα διαιρεμένο με τη μέση απόλυτη μεταβολή μίας εβδομάδας στα δεδομένα εκπαίδευσης της αντίστοιχης αφετηρίας. ΔMAE = διαφορά του MAE (log) από την απλοϊκή πρόβλεψη στις ίδιες αφετηρίες, με διάστημα 95% από bootstrap κινούμενων μπλοκ (αρνητικό = καλύτερο από την απλοϊκή). Η εκθετική εξομάλυνση επέλεξε α = 1 σε κάθε αφετηρία και επομένως ταυτίζεται με την απλοϊκή. Προβλέψεις μιας σειράς δηλώσεων, όχι λοιμώξεων. Πηγή: World Health Organization 2023 data.who.int, WHO Coronavirus (COVID-19) dashboard > More resources [Dashboard]. https://data.who.int/dashboards/covid19/more-resources

Πηγές: `machine-learning/covid/results/who_weekly/who_weekly_report.json`

### T10. Δερματολογία: εφάπαξ αποτέλεσμα του τελικού μοντέλου στο σύνολο ελέγχου ISIC 2018

[Markdown](tables/T10_derm_test.md) · [CSV](tables/T10_derm_test.csv)

Το τελικό μοντέλο (απόφαση #41: ResNet-18 με πλήρη προσαρμογή, ρυθμός μάθησης 0,0003, 11 εποχές) εκπαιδεύτηκε ξανά σε όλες τις 10.015 εικόνες ανάπτυξης και αξιολογήθηκε μία φορά στις εικόνες ελέγχου του ISIC 2018 Task 3· τίποτα δεν επιλέχθηκε ή ρυθμίστηκε με βάση αυτές. Η ISIC_0035068 έχει ετικέτα αλλά όχι εικόνα στο επίσημο αρχείο και εξαιρείται. Διαστήματα 95% με bootstrap εκατοστημορίων (2.000 επαναδειγματοληψίες βλαβών). Η ισορροπημένη ορθότητα CV (μέσος όρος ± ΤΑ στα 5 folds, T6) είναι η εκτίμηση ανάπτυξης. Εξωτερικό σύνολο ελέγχου από την ίδια πηγή (ίδιες κλινικές και μία εξωτερική πηγή), όχι ανεξάρτητη εξωτερική επικύρωση. Ερευνητικό πρωτότυπο· βαθμολογίες μοντέλου, όχι κλινικός κίνδυνος. Όχι για διάγνωση.

Πηγές: `machine-learning/dermatology/results/ham10000/holdout_isic2018.json`, `machine-learning/dermatology/results/ham10000/cv_summary.json`

### T11. Δερματολογία: αποτελέσματα ανά κλάση στο σύνολο ελέγχου ISIC 2018

[Markdown](tables/T11_derm_test_classes.md) · [CSV](tables/T11_derm_test_classes.csv)

Ευαισθησία (recall) και θετική προγνωστική αξία (precision) του τελικού μοντέλου ανά κλάση, με διαστήματα 95% από bootstrap βλαβών. Η θετική προγνωστική αξία εξαρτάται από το πόσο συχνή είναι κάθε κλάση σε αυτό το σύνολο ελέγχου. Δεν αποτελεί ισχυρισμό διαγνωστικής ακρίβειας.

Πηγές: `machine-learning/dermatology/results/ham10000/holdout_isic2018.json`

## Διαγράμματα

### F1. Διαβήτης: PR-AUC ελέγχου ανά μοντέλο (D5)

![Διαβήτης: PR-AUC ελέγχου ανά μοντέλο (D5)](figures/F1_d5_pr_auc.png)

[PNG](figures/F1_d5_pr_auc.png) · [SVG](figures/F1_d5_pr_auc.svg)

Σημεία: PR-AUC στις απομονωμένες γραμμές ελέγχου· γραμμές: διάστημα bootstrap 95%. Πορτοκαλοκόκκινο: το μοντέλο που επιλέχθηκε με διασταυρούμενη επικύρωση πριν από τον έλεγχο. Διακεκομμένη γραμμή: επίπεδο χωρίς ικανότητα (επιπολασμός στον έλεγχο). Οι άξονες διαφέρουν ανάμεσα στα πάνελ· τα σύνολα δεδομένων είναι χωριστά προβλήματα και δεν πρέπει να συγκρίνονται.

Πηγές: `machine-learning/diabetes/results/cdc_binary/final_test_seed20261130.json`, `machine-learning/diabetes/results/early_stage/final_test_seed20261130.json`, `machine-learning/diabetes/results/pima/final_test_seed20261130.json`

### F2. Διαβήτης: διαφορά PR-AUC από τη λογιστική παλινδρόμηση (έλεγχος)

![Διαβήτης: διαφορά PR-AUC από τη λογιστική παλινδρόμηση (έλεγχος)](figures/F2_d5_paired_vs_logreg.png)

[PNG](figures/F2_d5_paired_vs_logreg.png) · [SVG](figures/F2_d5_paired_vs_logreg.svg)

Διαφορές ανά ζεύγη με bootstrap (διάστημα 95%). Αν το διάστημα περνά από το 0, το σύνολο ελέγχου δεν ξεχωρίζει το μοντέλο από τη λογιστική παλινδρόμηση.

Πηγές: `machine-learning/diabetes/results/cdc_binary/final_test_seed20261130.json`, `machine-learning/diabetes/results/early_stage/final_test_seed20261130.json`, `machine-learning/diabetes/results/pima/final_test_seed20261130.json`

### F3. Διαβήτης: οι σημαντικότερες μεταβλητές των μοντέλων που επιλέχθηκαν με CV

![Διαβήτης: οι σημαντικότερες μεταβλητές των μοντέλων που επιλέχθηκαν με CV](figures/F3_shap_top_features.png)

[PNG](figures/F3_shap_top_features.png) · [SVG](figures/F3_shap_top_features.svg)

Μέση απόλυτη παρεμβατική τιμή Shapley στις γραμμές ανάπτυξης (διάστημα bootstrap 95%), στην κλίμακα log-odds του μοντέλου. Περιγράφει τι χρησιμοποιεί το μοντέλο, όχι αιτίες νόσου.

Πηγές: `machine-learning/diabetes/results/cdc_binary/shap_dev_seed20261130.json`, `machine-learning/diabetes/results/early_stage/shap_dev_seed20261130.json`, `machine-learning/diabetes/results/pima/shap_dev_seed20261130.json`

### F4. Διαβήτης: βαθμονόμηση στις γραμμές ελέγχου

![Διαβήτης: βαθμονόμηση στις γραμμές ελέγχου](figures/F4_d5_calibration.png)

[PNG](figures/F4_d5_calibration.png) · [SVG](figures/F4_d5_calibration.svg)

Διάγραμμα αξιοπιστίας (10 ισομήκη διαστήματα· τα κενά παραλείπονται· εμβαδόν σημείου ανάλογο των γραμμών ελέγχου στο διάστημα) για τη λογιστική παλινδρόμηση και το μοντέλο που επιλέχθηκε με CV. Τα μικρά σύνολα ελέγχου (Early Stage 104 γραμμές, Pima 154) δίνουν θορυβώδη διαστήματα. Οι βαθμολογίες είναι έξοδοι μοντέλου, όχι κλινικός κίνδυνος.

Πηγές: `machine-learning/diabetes/results/cdc_binary/final_test_seed20261130.json`, `machine-learning/diabetes/results/early_stage/final_test_seed20261130.json`, `machine-learning/diabetes/results/pima/final_test_seed20261130.json`

### F5. Δερματολογία: ισορροπημένη ορθότητα επικύρωσης ανά fold (HAM10000)

![Δερματολογία: ισορροπημένη ορθότητα επικύρωσης ανά fold (HAM10000)](figures/F5_derm_cv_folds.png)

[PNG](figures/F5_derm_cv_folds.png) · [SVG](figures/F5_derm_cv_folds.svg)

Κάθε σημείο είναι ένα fold επικύρωσης της διασταυρούμενης επικύρωσης 5 folds ανά βλάβη· η μπάρα είναι ο μέσος όρος. Μόνο τεκμηρίωση ανάπτυξης· το αποτέλεσμα στο σύνολο ελέγχου ISIC 2018 είναι στον T10.

Πηγές: `machine-learning/dermatology/results/ham10000/cv_summary.json`

### F6. Δερματολογία: ευαισθησία ανά κλάση (διασταυρούμενη επικύρωση 5 folds)

![Δερματολογία: ευαισθησία ανά κλάση (διασταυρούμενη επικύρωση 5 folds)](figures/F6_derm_class_recall.png)

[PNG](figures/F6_derm_class_recall.png) · [SVG](figures/F6_derm_class_recall.svg)

Μέση ευαισθησία (recall) ανά διαγνωστική κλάση με την τυπική απόκλιση στα folds. Δεν αποτελεί ισχυρισμό διαγνωστικής ακρίβειας.

Πηγές: `machine-learning/dermatology/results/ham10000/cv_summary.json`

### F7. Ποσοστό με θετική ετικέτα διαβήτη ανά ομάδα ΔΜΣ (γραμμές ανάπτυξης)

![Ποσοστό με θετική ετικέτα διαβήτη ανά ομάδα ΔΜΣ (γραμμές ανάπτυξης)](figures/F7_bmi_bands.png)

[PNG](figures/F7_bmi_bands.png) · [SVG](figures/F7_bmi_bands.svg)

Μη σταθμισμένα δειγματικά ποσοστά με διαστήματα Wilson 95%· κελιά κάτω από 10 γραμμές αποκρύπτονται. Όχι επιπολασμός πληθυσμού. Το Early Stage δεν εμφανίζεται: δεν έχει μεταβλητή ΔΜΣ.

Πηγές: `machine-learning/diabetes/results/cdc_binary/descriptive_dev_seed20261130.json`, `machine-learning/diabetes/results/pima/descriptive_dev_seed20261130.json`

### F8. COVID-19: σφάλμα πρόβλεψης ανά ορίζοντα (εβδομαδιαία δηλωμένα κρούσματα ΠΟΥ)

![COVID-19: σφάλμα πρόβλεψης ανά ορίζοντα (εβδομαδιαία δηλωμένα κρούσματα ΠΟΥ)](figures/F8_covid_mase.png)

[PNG](figures/F8_covid_mase.png) · [SVG](figures/F8_covid_mase.svg)

Μέσο απόλυτο κλιμακωμένο σφάλμα (MASE) του log(1 + εβδομαδιαία δηλωμένα κρούσματα) ανά ορίζοντα, με κυλιόμενη αφετηρία. Το MASE διαιρεί κάθε σφάλμα με τη μέση απόλυτη μεταβολή μίας εβδομάδας στα δεδομένα εκπαίδευσης της αφετηρίας, οπότε η διακεκομμένη γραμμή στο 1 είναι η τυπική εβδομαδιαία μεταβολή. Η εκθετική εξομάλυνση επέλεξε α = 1 (το ανώτατο όριο του πλέγματός της) σε κάθε αφετηρία, οπότε προβλέπει την τελευταία παρατηρημένη τιμή, δηλαδή την απλοϊκή πρόβλεψη· γι' αυτό η γραμμή της συμπίπτει με την απλοϊκή. Προβλέψεις μιας σειράς δηλώσεων, όχι λοιμώξεων. Πηγή: World Health Organization 2023 data.who.int, WHO Coronavirus (COVID-19) dashboard > More resources [Dashboard]. https://data.who.int/dashboards/covid19/more-resources

Πηγές: `machine-learning/covid/results/who_weekly/who_weekly_report.json`

### F9. Δερματολογία: πίνακας σύγχυσης στο σύνολο ελέγχου ISIC 2018 (τελικό μοντέλο)

![Δερματολογία: πίνακας σύγχυσης στο σύνολο ελέγχου ISIC 2018 (τελικό μοντέλο)](figures/F9_derm_test_confusion.png)

[PNG](figures/F9_derm_test_confusion.png) · [SVG](figures/F9_derm_test_confusion.svg)

Γραμμές: πραγματική κλάση· στήλες: προβλεπόμενη κλάση. Κάθε κελί δείχνει το μερίδιο των εικόνων ελέγχου της πραγματικής κλάσης (και το πλήθος)· η διαγώνιος είναι η ευαισθησία (T11). Αξιολογήθηκε μία φορά· εξωτερικό σύνολο ελέγχου από την ίδια πηγή. Δεν αποτελεί ισχυρισμό διαγνωστικής ακρίβειας.

Πηγές: `machine-learning/dermatology/results/ham10000/holdout_isic2018.json`
