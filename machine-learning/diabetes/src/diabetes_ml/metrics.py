"""Binary classification metrics (positive class = 1).

``scores`` are continuous model outputs used for ranking metrics (probability of
class 1, or an SVM decision value). ``proba`` is only given when the model
outputs probabilities; the Brier score is undefined otherwise. Threshold-based
metrics use the model's default decision rule; threshold tuning is a later
milestone (D4).
"""
from __future__ import annotations

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

METRIC_NAMES = (
    "accuracy", "balanced_accuracy", "precision", "recall", "specificity",
    "f1", "roc_auc", "pr_auc", "brier",
)


def binary_metrics(y_true, y_pred, scores, proba=None) -> dict:
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "balanced_accuracy": balanced_accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, zero_division=0),
        "recall": recall_score(y_true, y_pred, zero_division=0),
        "specificity": tn / (tn + fp) if (tn + fp) else 0.0,
        "f1": f1_score(y_true, y_pred, zero_division=0),
        "roc_auc": roc_auc_score(y_true, scores),
        "pr_auc": average_precision_score(y_true, scores),
        "brier": brier_score_loss(y_true, proba) if proba is not None else None,
        "confusion_matrix": [[int(tn), int(fp)], [int(fn), int(tp)]],
        "prevalence": float(y_true.mean()),
    }
