# Chapter 5 (Results): proposed tables and figures

A proposal for Alice; she decides what goes in. Every table and figure is generated from the committed result records (`docs/thesis/`, English; `docs/thesis/el/`, Greek). This file only says what each item shows. It does not interpret the results; the interpretation is Alice's to write.

Structure: one section per research-question candidate (`docs/PROJECT_SCOPE.md`), then the remaining core and time-boxed work.

## Proposed order

| Section | Main text | Appendix | What it reports |
|---|---|---|---|
| 5.1 Data and splits | **T1** | | Sizes, test prevalence and grouping of every dataset; the dermatology row now includes the ISIC 2018 test set |
| 5.2 RQ1: diabetes models against baselines | **T2**, **F2**, **T4**, **F4** | T3, F1 | T2: one-time test (D5) results for all models, with 95% CIs; F2: each model minus logistic regression (paired); T4: the three decision rules of the selected model; F4: calibration. F1 repeats T2's PR-AUC, so it can go to the appendix; T3 (31 rows) is F2 as a table |
| 5.3 RQ2: dermatology CNN | **T6**, **T10**, **T11**, **F9** | T7, F5, F6 | T6: 5-fold CV that chose the model; T10: one-time ISIC 2018 test result of the final model; T11: recall and precision per class; F9: confusion matrix (where the errors go). T7/F5/F6 are CV detail |
| 5.4 RQ3: explanations | **F3**, Grad-CAM figure (if approved, below) | T5, all 21 Grad-CAM images | F3: top SHAP features per dataset (development rows); T5: the same with intervals and rank stability (29 rows) |
| 5.5 Age / BMI analytics | **F7** | T8 | Label share by BMI band (development rows; not population prevalence); T8 has 35 rows |
| 5.6 COVID-19 forecasting (time-boxed) | **F8** | T9 | Forecast error by horizon; T9 has 96 rows |
| 5.7 Reproducibility | short paragraph | `docs/reproducibility/RERUN.md` | Every result re-run from a clean commit: exact for all, except CDC thresholds that differ around 1e-14 |

Main text: 6 tables and 7 figures, plus Grad-CAM if approved. If the chapter is too long, move F4 and F7 to the appendix first.

**Failure cases** (required by the Definition of Done, Chapter 5): F9 and T11 (melanoma and akiec have the lowest precision), the misclassified Grad-CAM examples, and T4 (on small test sets, test recall can differ from the development target).

## Rules for the text (from the protocol)

- Datasets are separate tasks: never compare a number from one dataset with a number from another.
- Report every estimate with its 95% interval, as the tables do.
- Pima is not confirmatory: its test rows were seen in Experiment 0. Experiment 0 stays separate from the formal experiments.
- The dermatology test set has the same source as the training data (same clinics plus one external source). It is not independent external validation.
- Scores are model outputs, not probabilities of disease. Nothing is a diagnosis.

## Grad-CAM: recommendation

**Facts:**
- There are 21 images, all from the ISIC 2018 test set. They were chosen by a rule fixed before the evaluation: the first 3 images of each class by image ID. The model got 14 of the 21 right.
- Licence: CC BY-NC 4.0 (Harvard Dataverse terms; checked on 2026-12-01). It allows non-commercial use and adaptations, with attribution and a note of the change. A dissertation is non-commercial use.
- The images are dermoscopy close-ups with no faces or identifiers.

**Recommendation:**
1. **Main text:** one figure with the first image of each class (7 images, the same fixed rule). It contains 4 correct and 3 wrong predictions, so it is not a selection of good examples. Candidate (local file, not committed): `machine-learning/dermatology/runs/gradcam/candidate_main_first_per_class.png`.
2. **Appendix:** all 21 images. Candidate: `machine-learning/dermatology/runs/gradcam/candidate_appendix_all21.png`.
3. **Caption must say:**
   - Grad-CAM shows *where* the model put weight for the predicted class, not *why*;
   - the map is coarse (7×7 before upsampling);
   - it is not validated lesion localisation and can highlight artefacts;
   - attribution: "Images: HAM10000 / ISIC 2018 test set (Tschandl et al., 2018), CC BY-NC 4.0; heat map added."
4. **Keep the images out of the repository.** They go in the dissertation document only.
5. **Alice to confirm with the university:** depositing the dissertation in its repository counts as non-commercial use. This is normally the case.

**Optional improvement:** the overlays use a rainbow colour map ("jet"). It prints badly in greyscale and is hard to read for colour-blind readers. A single-hue map such as "inferno" would be clearer. This means running `derm_ml.gradcam` again: it reads the same 21 test images to redraw the maps, and nothing is evaluated or selected. It needs Alice's agreement.
