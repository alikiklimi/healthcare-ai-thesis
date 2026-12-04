# T7. Dermatology: per-class recall (5-fold development CV)

Mean ± sample SD over folds. Small classes (e.g. df, vasc, akiec) have few images per fold, so their recall varies more between folds.

| Model | akiec | bcc | bkl | df | mel | nv | vasc |
|---|---|---|---|---|---|---|---|
| ResNet-18 (fine-tuned) | 0.731 ± 0.124 | 0.810 ± 0.072 | 0.635 ± 0.055 | 0.748 ± 0.071 | 0.712 ± 0.039 | 0.769 ± 0.086 | 0.958 ± 0.030 |
| Small CNN (from scratch) | 0.621 ± 0.073 | 0.525 ± 0.024 | 0.396 ± 0.028 | 0.496 ± 0.129 | 0.597 ± 0.031 | 0.670 ± 0.017 | 0.887 ± 0.078 |
| ResNet-18 (frozen features) | 0.618 ± 0.090 | 0.675 ± 0.056 | 0.347 ± 0.046 | 0.339 ± 0.178 | 0.499 ± 0.117 | 0.616 ± 0.095 | 0.838 ± 0.055 |

Sources: `machine-learning/dermatology/results/ham10000/cv_summary.json`
