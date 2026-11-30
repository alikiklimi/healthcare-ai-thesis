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
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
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


# ── Threshold selection (D4) ─────────────────────────────────────────────────
# Predeclared policies. Thresholds are chosen on out-of-fold predictions from
# TRAINING rows only, then applied unchanged to the validation fold.
# PROPOSED (DECISIONS.md #12); the 0.80 recall target is illustrative, not clinical.
THRESHOLD_POLICIES = ("max_f1", "recall_0.80")
THRESHOLD_METRICS = ("accuracy", "balanced_accuracy", "precision", "recall", "specificity", "f1")


def select_threshold(y_true, scores, policy: str) -> float:
    """Return the score threshold t (predict positive when score >= t) for a policy."""
    y_true = np.asarray(y_true)
    scores = np.asarray(scores, dtype=float)
    if policy == "max_f1":
        precision, recall, thresholds = precision_recall_curve(y_true, scores)
        precision, recall = precision[:-1], recall[:-1]  # last point has no threshold
        denom = precision + recall
        f1 = np.divide(2 * precision * recall, denom, out=np.zeros_like(denom), where=denom > 0)
        return float(thresholds[int(np.argmax(f1))])
    if policy.startswith("recall_"):
        target = float(policy.removeprefix("recall_"))
        _, tpr, thresholds = roc_curve(y_true, scores, drop_intermediate=False)
        index = int(np.argmax(tpr >= target))  # thresholds decrease: first hit = highest threshold
        threshold = thresholds[index]
        return float(threshold) if np.isfinite(threshold) else float(scores.max())
    raise ValueError(f"Unknown threshold policy: {policy}")


def metrics_at_threshold(y_true, scores, threshold: float) -> dict:
    scores = np.asarray(scores, dtype=float)
    full = binary_metrics(y_true, (scores >= threshold).astype(int), scores)
    return {"threshold": float(threshold), **{k: full[k] for k in THRESHOLD_METRICS},
            "confusion_matrix": full["confusion_matrix"]}


# ── Calibration assessment (D4) ──────────────────────────────────────────────

def calibration_summary(y_true, proba, n_bins: int = 10) -> dict:
    """Expected calibration error and equal-width reliability bins."""
    y_true = np.asarray(y_true, dtype=float)
    proba = np.asarray(proba, dtype=float)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    which = np.clip(np.digitize(proba, edges[1:-1], right=False), 0, n_bins - 1)
    bins, ece = [], 0.0
    for b in range(n_bins):
        mask = which == b
        n = int(mask.sum())
        mean_pred = float(proba[mask].mean()) if n else None
        observed = float(y_true[mask].mean()) if n else None
        if n:
            ece += n / len(y_true) * abs(observed - mean_pred)
        bins.append({"lo": float(edges[b]), "hi": float(edges[b + 1]), "n": n,
                     "sum_pred": float(proba[mask].sum()), "sum_obs": float(y_true[mask].sum()),
                     "mean_pred": mean_pred, "observed_rate": observed})
    return {"ece": float(ece), "bins": bins}
