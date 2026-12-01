# HAM10000 and ISIC 2018 Task 3 test: data audit

**Date:** 2026-12-01 · **Branch:** `data/ham10000-audit` · **Scope:** integrity, labels, grouping and duplicates. No model has been trained. The test set was read only for integrity and duplicate checks, never for modelling.

Scripts: `machine-learning/dermatology/scripts/audit_ham10000.py` and `near_duplicates.py` (Python 3.14.10, Pillow 13.0.0, NumPy 2.5.5). Both run with `python -I` and treat the files as untrusted data. Zip members are checked before extraction: no absolute paths, no `..`, no links, `.jpg` only, and a decompression-bomb limit. Outputs are aggregate counts and public ISIC image ids only.

## Integrity

| Check | HAM10000 (development) | ISIC 2018 Task 3 test (hold-out) |
|---|---|---|
| Archive MD5 vs. Dataverse | match | match |
| Zip CRC, unsafe members | OK, none | OK, none (one macOS `.DS_Store` skipped) |
| Image files / label rows | 10,015 / 10,015 | 1,511 / 1,512 |
| Labels without image | 0 | 1 (`ISIC_0035068`, `nv`, no metadata). Excluded, so evaluation uses 1,511 images |
| Corrupt images | 0 | 0 |
| Size / mode | all 600×450 RGB | all 600×450 RGB |

## Labels and groups (HAM10000)

- **7,470 lesions** for 10,015 images:

  | Images per lesion | 1 | 2 | 3 | 4 | 5 | 6 |
  |---|---|---|---|---|---|---|
  | Lesions | 5,514 | 1,423 | 490 | 34 | 5 | 4 |

  No lesion has conflicting diagnoses.
- **Class imbalance:**
  - `nv` is 67% of images (72% of lesions). The smallest classes are `df` (115 images, 73 lesions) and `vasc` (142 images, 98 lesions).
  - With 5-fold lesion-aware CV, a validation fold holds about 15 `df` lesions, so per-class estimates for small classes will be wide. Report bootstrap intervals.
- **How labels were confirmed differs by class:**
  - `akiec`, `bcc` and `mel` are 100% histopathology.
  - 55% of `nv` labels come from follow-up rather than histology.
  - `df` and `vasc` are about half expert consensus.

  This is a known source of label noise and should be discussed in the dissertation.
- **Metadata:**
  - Sex: male 5,406, female 4,552, unknown 57.
  - Age: 0–85 (median 50), 57 missing.
  - 4 acquisition sources; 15 body sites.

  None of these are model inputs in the planned image-only CNN.

## Duplicates

**Exact duplicates (SHA-256):**
- Development set: 2 pairs, each within the same lesion, so lesion grouping already handles them.
- Test vs. development: 0.

**Near-duplicates.** The first attempt used an 8×8 difference hash and flagged 19,230 cross-lesion pairs. Those were almost all false positives: dermoscopy images are smooth with dark borders, which makes the hash too coarse. That result was discarded.

The calibrated method compares 64×64 grayscale centre crops (inner 70%) using Pearson correlation. It was calibrated against known pairs:

| Pairs | Median | 95th | 99th | 99.9th | Max |
|---|---|---|---|---|---|
| Same lesion (3,207 pairs) | 0.54 | 0.94 | 0.996 | 0.9998 | — |
| Random different lesions (199,962 pairs) | 0.33 | 0.73 | 0.82 | 0.89 | 0.956 |

**Interpretation.** A correlation of ≥ 0.98 identifies near-identical copies of the same photograph. About 1% of same-lesion pairs reach it, and no random different-lesion pair does. Different photos of the same lesion **cannot** be separated from different lesions this way, because the two distributions overlap heavily.

**Findings at ≥ 0.98:**
- **Development set:** 1 cross-lesion pair, `ISIC_0030074` (`HAM_0000140`) and `ISIC_0025226` (`HAM_0004919`), correlation 0.999. Both are `nv`, histology-confirmed, with identical age, sex, site and source. This is very likely one lesion recorded under two ids. **Action:** merge both ids into one split group.
- **Test vs. development:** **0 test images** have a near-identical copy in development. The best match is 0.976, and the top matches often carry different diagnoses, which suggests look-alikes rather than copies. At ≥ 0.95, 75 test images have a candidate match; that is in the range random different-lesion pairs also reach.

**Residual risk (state as a limitation):** the test set comes from the same clinics, plus a 316-image "external" source. Its lesion ids (`HAMTEST_`) cannot be linked to the development set's (`HAM_`). The same lesion photographed at another visit therefore cannot be ruled out with these methods. Hold-out results should be described as "same-source external test set", not as independent external validation.

## Consequences for the split (decision #24)

1. Group by `lesion_id`, with `HAM_0000140` and `HAM_0004919` merged.
2. Use stratified group k-fold on lesions within the 10,015 development images. The ISIC 2018 test set stays untouched until the single final evaluation.
3. Report class-wise recall, macro-F1 and balanced accuracy with bootstrap intervals (reuse `diabetes_ml.bootstrap` with lesion groups). Raw accuracy is dominated by `nv`.
