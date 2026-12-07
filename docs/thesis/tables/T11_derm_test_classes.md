# T11. Dermatology: per-class results on the ISIC 2018 test set

Recall (sensitivity) and precision (positive predictive value) of the final model per class, with 95% lesion-bootstrap intervals. Precision depends on how common each class is in this test set. Not a diagnostic accuracy claim.

| Class | Test images | Recall [95% CI] | Precision [95% CI] |
|---|---|---|---|
| akiec | 43 | 0.860 [0.725, 0.970] | 0.457 [0.323, 0.584] |
| bcc | 93 | 0.774 [0.670, 0.863] | 0.713 [0.603, 0.816] |
| bkl | 217 | 0.742 [0.675, 0.803] | 0.641 [0.576, 0.707] |
| df | 44 | 0.727 [0.595, 0.854] | 0.653 [0.487, 0.816] |
| mel | 171 | 0.696 [0.616, 0.777] | 0.447 [0.377, 0.522] |
| nv | 908 | 0.764 [0.732, 0.797] | 0.955 [0.934, 0.972] |
| vasc | 35 | 0.857 [0.714, 0.968] | 0.833 [0.680, 0.962] |

Sources: `machine-learning/dermatology/results/ham10000/holdout_isic2018.json`
