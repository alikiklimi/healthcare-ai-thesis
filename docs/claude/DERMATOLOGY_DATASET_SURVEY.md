# Dermatology dataset survey (pre-selection)

**Date:** 2026-12-01 · **Status:** PROPOSAL. Nothing downloaded, nothing approved.
**Purpose:** Choose the image source, image modality, class taxonomy and split unit for research question 2: *"How effectively does a transfer-learning CNN classify a precisely defined set of dermoscopic images?"* (`docs/PROJECT_SCOPE.md`). This is required before Gate 4 (`DEFINITION_OF_DONE.md`).

Facts are marked **VERIFIED** (read on the official source page or API on 2026-12-01) or **TO_VERIFY** (from secondary sources, papers or memory, and not to be cited until checked). This is a research prototype; no clinical claim follows from any choice here.

## 1. Constraints from the project documents

- **Modality:** the scope promises *dermoscopic* images and excludes "blanket smartphone-photo validation when trained on dermoscopy". Smartphone photos may only be studied as an explicitly labelled domain-shift experiment.
- **Split unit:** the protocol requires lesion- or patient-aware splits whenever IDs exist (`ML_EXPERIMENTAL_PROTOCOL.md` §2).
- **Licence:** must allow non-commercial academic use. Images, raw data and weights stay out of Git. Images must not be uploaded anywhere without approval.
- **Compute (observed):** this machine has 16 CPU cores, 15 GB RAM and an AMD Radeon RX 6700-class GPU (gfx1031). It has **no NVIDIA/CUDA**. PyTorch on ROCm does not officially support gfx1031. The commonly reported workaround (`HSA_OVERRIDE_GFX_VERSION=10.3.0`) is unofficial, and some users report it stopped working on newer ROCm builds (TO_VERIFY on this machine). The plan must therefore also work CPU-only at 224 px. A dataset of a few GB is practical; tens of GB is not.

## 2. Candidates

| Dataset | Modality | Size | Labels | Grouping IDs | Licence | Fit |
|---|---|---|---|---|---|---|
| **HAM10000** (Tschandl et al., 2018) | Dermoscopy | 10,015 images, ≈2.8 GB (VERIFIED file sizes) | 7 classes: akiec, bcc, bkl, df, mel, nv, vasc | `lesion_id`: images of the same lesion share an ID (documented in the paper) | **CC BY-NC 4.0** (VERIFIED, Dataverse terms of use, version 4.0, 2023-02-07) | **Primary candidate** |
| **ISIC 2018 Task 3 test set** (same Dataverse record) | Dermoscopy | ≈421 MB; 1,512 images (count TO_VERIFY) | Same 7 classes; ground truth published (VERIFIED file present) | TO_VERIFY | Same record and terms (VERIFIED) | **Candidate external hold-out** |
| **PAD-UFES-20** (Pacheco et al., 2020) | **Smartphone clinical photos** (not dermoscopy) | 2,298 images, 1,641 lesions, 1,373 patients | 6 classes: ACK 730, BCC 845, MEL 52, NEV 244, SCC 192, SEK 235 (paper Table 2) | Patient and lesion IDs | **CC BY 4.0** (VERIFIED, Mendeley page) | Optional **domain-shift** study only |
| ISIC 2019 training | Dermoscopy | 25,331 images (VERIFIED, ISIC challenge page) | 8 classes | Partial; includes HAM10000 | CC BY-NC (challenge page). The BCN20000 portion is also published as CC BY 4.0 (2024 paper) | Not recommended (see §3) |
| ISIC 2020 (SIIM-ISIC) | Dermoscopy | 33,126 images, 2,056 patients | Melanoma vs. other; about 1–2% melanoma (TO_VERIFY) | `patient_id`, `lesion_id` (v2) | CC BY-NC 4.0 (ISIC challenge page) | Not recommended (see §3) |
| Derm7pt (Kawahara et al., 2019) | Dermoscopy and clinical pairs | 1,011 cases | 7-point criteria and diagnosis | Case | Reported CC BY-NC-SA 4.0 (TO_VERIFY); registration on the SFU site | Too small to be primary |
| Fitzpatrick17k, DDI | Clinical photos | — | Many conditions and skin tones | — | Fitzpatrick17k licence varies per image; DDI requires a data-use agreement (TO_VERIFY) | Out of scope (not dermoscopy). Relevant only as a cited fairness limitation |

## 3. Why HAM10000 (+ ISIC 2018 test) is recommended

1. **It matches the promised modality.** It is dermoscopy, with seven well-documented classes.
2. **Grouping is available.** `lesion_id` allows lesion-aware splits. This matters because of documented duplication across ISIC images:
   - Cassidy et al. (2022) found duplicates within and between ISIC releases, including across train and test.
   - Abhishek et al. (2024) showed that DermaMNIST, which is derived from HAM10000, has the same lesion in train, validation and test.

   A naive image-level split would therefore leak and inflate scores.
3. **It has a genuinely untouched external test set.** The official ISIC 2018 Task 3 test images and ground truth are in the same record. We could develop on HAM10000 with lesion-aware CV and evaluate once on that set. Whether its lesions overlap with the training lesions must be checked before relying on it, because the IDs and duplicates are TO_VERIFY.
4. **Size and licence are workable.** About 2.8 GB fits the local hardware, and CC BY-NC 4.0 permits non-commercial academic use with attribution. Redistribution of the images is not needed and is not planned.
5. **Larger ISIC sets add cost and leakage risk without serving the research question.**
   - ISIC 2019 contains HAM10000, so mixing the two creates cross-set duplicates.
   - ISIC 2020 is a heavily imbalanced binary task on more than 30k images, which is too heavy for CPU-only training.

**Known limitations to state in the dissertation:** the data come from two centres (Vienna and Queensland, per the paper; TO_VERIFY wording). Skin types are predominantly lighter, and the class balance is dominated by `nv` (about 67%; TO_VERIFY from the metadata). Labels mix histopathology, follow-up and expert consensus (`dx_type`).

## 4. Decisions needed (Alice and supervisor)

| # | Decision | Options | Engineering recommendation |
|---|---|---|---|
| S1 | Dataset | HAM10000 / other | HAM10000 for development, plus the ISIC 2018 Task 3 test set as the one-time hold-out |
| S2 | Task / taxonomy | (a) 7-class as published; (b) binary "malignant" (mel + bcc + akiec) vs. benign; (c) both | **(c)**: 7-class as the primary task (macro-F1, balanced accuracy, per-class recall), plus a predeclared binary view derived from the same model's outputs. The grouping of akiec under "malignant" needs supervisor wording; actinic keratosis is pre-malignant. |
| S3 | Split unit | Image / lesion | **Lesion** (`lesion_id`), stratified group k-fold. Seed and split file frozen before any model comparison, as in the diabetes harness |
| S4 | Models | Small CNN from scratch (baseline) vs. ImageNet-pretrained CNN (e.g. ResNet-18/50, EfficientNet-B0) with fine-tuning | Both, as Gate 4 requires. Pretrained weights come from the framework's official model hub only, with checksums recorded. |
| S5 | Framework | PyTorch + torchvision / TensorFlow-Keras | **PyTorch + torchvision**. CPU and ROCm builds both exist, Grad-CAM is straightforward, and it is one new dependency in a separate `machine-learning/dermatology/` package. Keras is equally defensible; the choice should be recorded. |
| S6 | Compute | Local CPU / local ROCm (unofficial) / cloud GPU | Start local: test ROCm, fall back to CPU at 224 px with a bounded budget. A cloud GPU would mean uploading images and needs explicit approval. |
| S7 | Smartphone photos (PAD-UFES-20) | Skip / domain-shift study | Optional and time-boxed: evaluate the dermoscopy model on PAD-UFES-20 to *measure* the performance drop, never to claim phone-photo support. This also answers the proposal's camera-capture item honestly. |

## 5. Proposed next steps (after approval of S1, S3)

1. **Download, after explicit approval.** Fetch HAM10000 from the official Dataverse record into the git-ignored `data/raw/ham10000/`, then record the sha256 values in `DATASET_REGISTRY.md` and `SHA256SUMS`.
2. **Audit the data.** Check class counts, `lesion_id` and `dx_type` distributions, exact and near-duplicate images within HAM10000 and against the ISIC 2018 test set, image sizes, and corrupt files. Figures are aggregate only; no image goes into Git.
3. **Freeze the lesion-aware split and write a feasibility timing probe.** Measure one epoch on CPU and on ROCm.
4. **Run the baseline CNN, then transfer learning, then Grad-CAM.** Use the same artifact contract as the diabetes harness: commit, versions, checksums and split fingerprints.

## Sources

- HAM10000 Dataverse record, doi:10.7910/DVN/DBW86T (terms and file list read via the Dataverse API, 2026-12-01)
- Tschandl et al., *Sci. Data* 2018, "The HAM10000 dataset…": https://pmc.ncbi.nlm.nih.gov/articles/PMC6091241
- PAD-UFES-20, Mendeley doi:10.17632/zr7vgbcyr2.1: https://data.mendeley.com/datasets/zr7vgbcyr2/1 ; paper: https://pmc.ncbi.nlm.nih.gov/articles/PMC7479321
- ISIC challenge data and licences: https://challenge.isic-archive.com/data/
- ISIC 2020, doi:10.34970/2020-DS01 ; Rotemberg et al., *Sci. Data* 2021: https://pmc.ncbi.nlm.nih.gov/articles/PMC7843971
- BCN20000: https://arxiv.org/abs/1908.02288 ; 2024 data descriptor: https://link.springer.com/10.1038/s41597-024-03387-w
- Derm7pt: https://derm.cs.sfu.ca/Welcome.html
- Cassidy et al., "Analysis of the ISIC image datasets", *Med. Image Anal.* 2022, doi:10.1016/j.media.2021.102305: https://e-space.mmu.ac.uk/631025
- Abhishek et al., quality of DermaMNIST and Fitzpatrick17k: https://arxiv.org/abs/2401.14497 ; https://derm.cs.sfu.ca/critique/
- ROCm on gfx1031 (community reports, unofficial): https://github.com/ROCm/ROCm/issues/2527 ; https://discuss.pytorch.org/t/romc-linux-process-finished-with-exit-code-139-interrupted-by-signal-11-sigsegv/176540
