# ISIC 2018 Task 3 test set: one-time evaluation (decision #41)

Model: ResNet-18 fine-tuned, refit on all 10,015 development images for 11 epochs (`resnet18-foldall-lr0.0003-20261206T193135Z`, code `fbf691bf13`). Test: 1,511 images of 1,222 lesions; excluded: ISIC_0035068 (label without image).

Same-source external test set (same clinics plus one external source; lesion ids cannot be linked to the development set), not independent external validation. Evaluated once; nothing was selected or tuned on it. Research prototype; not a diagnosis.

| Metric | Value [95% CI, lesion bootstrap] |
|---|---|
| Balanced accuracy (predeclared) | 0.774 [0.735, 0.810] |
| Macro-F1 | 0.708 [0.667, 0.742] |
| Macro AUROC (one-vs-rest) | 0.960 [0.952, 0.967] |
| Accuracy | 0.758 [0.733, 0.782] |

| Class | n | Recall [95% CI] | Precision [95% CI] |
|---|---|---|---|
| akiec | 43 | 0.860 [0.725, 0.970] | 0.457 [0.323, 0.584] |
| bcc | 93 | 0.774 [0.670, 0.863] | 0.713 [0.603, 0.816] |
| bkl | 217 | 0.742 [0.675, 0.803] | 0.641 [0.576, 0.707] |
| df | 44 | 0.727 [0.595, 0.854] | 0.653 [0.487, 0.816] |
| mel | 171 | 0.696 [0.616, 0.777] | 0.447 [0.377, 0.522] |
| nv | 908 | 0.764 [0.732, 0.797] | 0.955 [0.934, 0.972] |
| vasc | 35 | 0.857 [0.714, 0.968] | 0.833 [0.680, 0.962] |

Confusion matrix (rows = true, columns = predicted; order akiec, bcc, bkl, df, mel, nv, vasc):

```
   37     1     0     1     3     1     0
    9    72     7     2     2     0     1
   15     7   161     4    24     6     0
    4     1     4    32     0     2     1
    5     3    16     3   119    23     2
   11    15    62     6   118   694     2
    0     2     1     1     0     1    30
```
