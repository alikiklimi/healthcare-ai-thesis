"""Multiclass metrics for the 7-class HAM10000 task.

Selection / early-stopping metric (predeclared): balanced accuracy, i.e. the
mean of per-class recalls. Raw accuracy is reported but is dominated by `nv`
(67% of images). Scores are model outputs, not calibrated clinical probabilities.
"""
from __future__ import annotations

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from .data import CLASSES

SELECTION_METRIC = "balanced_accuracy"


def multiclass_metrics(y_true, proba, classes=CLASSES) -> dict:
    y_true = np.asarray(y_true)
    proba = np.asarray(proba, dtype=float)
    labels = list(range(len(classes)))
    y_pred = proba.argmax(axis=1)
    present = sorted(set(y_true.tolist()))
    try:
        auroc = float(roc_auc_score(y_true, proba[:, present] / proba[:, present].sum(axis=1, keepdims=True),
                                    multi_class="ovr", average="macro", labels=present)) if len(present) > 1 else None
    except ValueError:
        auroc = None
    recall = recall_score(y_true, y_pred, labels=labels, average=None, zero_division=0)
    precision = precision_score(y_true, y_pred, labels=labels, average=None, zero_division=0)
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)),
        "macro_auroc_ovr": auroc,
        "recall": {c: float(r) for c, r in zip(classes, recall)},
        "precision": {c: float(p) for c, p in zip(classes, precision)},
        "support": {c: int((y_true == i).sum()) for i, c in enumerate(classes)},
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=labels).tolist(),
    }
