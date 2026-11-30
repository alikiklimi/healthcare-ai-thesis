"""Bootstrap confidence intervals for held-out evaluation (prepared for D5).

The final test set is evaluated once, with a model and threshold that were fixed
on development data. These helpers quantify the sampling uncertainty of that
single evaluation; they never select anything.

Method
------
* Percentile bootstrap, default 2000 resamples, 95% intervals.
* **Cluster (group) resampling**: whole groups are drawn with replacement, so
  rows sharing a group (e.g. identical Early Stage records) always move
  together, matching how the splits were made. Without groups, every row is its
  own group (ordinary bootstrap).
* Each resample is represented as integer weights on the original rows, so the
  same draws can be reused for several models (paired comparisons).
* A resample on which a metric is undefined (e.g. no positives, so ROC-AUC does
  not exist; no predicted positives, so precision is undefined) is skipped *for
  that metric* and counted in ``n_undefined``. Intervals are reported only when
  at least ``min_valid_fraction`` of resamples were valid.

Positive class = 1. ``threshold`` follows ``metrics.select_threshold``: predict
positive when score >= threshold.
"""
from __future__ import annotations

from collections.abc import Iterator

import numpy as np

BOOTSTRAP_METRICS = (
    "accuracy", "balanced_accuracy", "precision", "recall", "specificity",
    "f1", "roc_auc", "pr_auc", "brier",
)
DEFAULT_N_BOOT = 2000
DEFAULT_SEED = 20261201


def bootstrap_weights(
    n_rows: int, groups=None, n_boot: int = DEFAULT_N_BOOT, seed: int = DEFAULT_SEED
) -> Iterator[np.ndarray]:
    """Yield ``n_boot`` integer row-weight vectors from a (cluster) bootstrap.

    With groups, each group's weight is how often it was drawn; all its rows get
    that weight. Deterministic for a given seed.
    """
    if n_boot < 1:
        raise ValueError("n_boot must be >= 1")
    if groups is None:
        codes = np.arange(n_rows)
    else:
        groups = np.asarray(groups)
        if len(groups) != n_rows:
            raise ValueError("groups must have one entry per row")
        _, codes = np.unique(groups, return_inverse=True)
    n_groups = int(codes.max()) + 1 if n_rows else 0
    rng = np.random.default_rng(seed)
    uniform = np.full(n_groups, 1.0 / n_groups)
    for _ in range(n_boot):
        yield rng.multinomial(n_groups, uniform)[codes]


class _Scorer:
    """Precomputes score ranks once so each weighted resample costs O(n).

    ROC-AUC and average precision are computed from per-score-level weighted
    class totals, treating tied scores exactly as scikit-learn does (validated
    against ``roc_auc_score`` / ``average_precision_score`` in the tests).
    """

    def __init__(self, y_true, scores, threshold: float, proba=None):
        self.y = np.asarray(y_true).astype(int)
        self.s = np.asarray(scores, dtype=float)
        if self.y.shape != self.s.shape:
            raise ValueError("y_true and scores must have the same length")
        self.pos = self.y == 1
        self.pred = self.s >= threshold
        _, self.level = np.unique(self.s, return_inverse=True)  # ascending score levels
        self.n_levels = int(self.level.max()) + 1 if self.y.size else 0
        self.p = None if proba is None else np.asarray(proba, dtype=float)

    def __call__(self, weights=None, metrics=BOOTSTRAP_METRICS) -> dict:
        w = np.ones(self.y.size) if weights is None else np.asarray(weights, dtype=float)
        pos, pred = self.pos, self.pred
        tp = w[pos & pred].sum()
        fn = w[pos & ~pred].sum()
        fp = w[~pos & pred].sum()
        tn = w[~pos & ~pred].sum()
        total = tp + fn + fp + tn
        n_pos, n_neg = tp + fn, tn + fp

        def ratio(a, b):
            return a / b if b > 0 else np.nan

        out = {}
        recall, specificity = ratio(tp, n_pos), ratio(tn, n_neg)
        for m in metrics:
            if m == "accuracy":
                out[m] = ratio(tp + tn, total)
            elif m == "balanced_accuracy":
                out[m] = (recall + specificity) / 2 if n_pos > 0 and n_neg > 0 else np.nan
            elif m == "precision":
                out[m] = ratio(tp, tp + fp)
            elif m == "recall":
                out[m] = recall
            elif m == "specificity":
                out[m] = specificity
            elif m == "f1":
                out[m] = ratio(2 * tp, 2 * tp + fp + fn)
            elif m == "roc_auc":
                out[m] = self._roc_auc(w, n_pos, n_neg)
            elif m == "pr_auc":
                out[m] = self._average_precision(w, n_pos)
            elif m == "brier":
                out[m] = (float(np.sum(w * (self.p - self.y) ** 2) / total)
                          if self.p is not None and total > 0 else np.nan)
        return out

    def _level_totals(self, w):
        pos_w = np.bincount(self.level, weights=w * self.pos, minlength=self.n_levels)
        neg_w = np.bincount(self.level, weights=w * ~self.pos, minlength=self.n_levels)
        return pos_w, neg_w

    def _roc_auc(self, w, n_pos, n_neg):
        if n_pos <= 0 or n_neg <= 0:
            return np.nan
        pos_w, neg_w = self._level_totals(w)
        neg_below = np.cumsum(neg_w) - neg_w
        return float((pos_w @ neg_below + 0.5 * pos_w @ neg_w) / (n_pos * n_neg))

    def _average_precision(self, w, n_pos):
        if n_pos <= 0:
            return np.nan
        pos_w, neg_w = self._level_totals(w)
        tp_c = np.cumsum(pos_w[::-1])  # thresholds from highest score down
        fp_c = np.cumsum(neg_w[::-1])
        seen = tp_c + fp_c
        precision = np.divide(tp_c, seen, out=np.zeros_like(tp_c), where=seen > 0)
        return float(np.sum(pos_w[::-1] / n_pos * precision))


def weighted_metrics(y_true, scores, threshold: float, weights=None, proba=None,
                     metrics=BOOTSTRAP_METRICS) -> dict:
    """Metrics under integer/float row weights; ``nan`` where undefined."""
    return _Scorer(y_true, scores, threshold, proba)(weights, metrics)


def _interval(values: np.ndarray, alpha: float, min_valid: int) -> dict:
    valid = values[~np.isnan(values)]
    out = {"n_valid": int(valid.size), "n_undefined": int(values.size - valid.size)}
    if valid.size >= min_valid:
        lo, hi = np.quantile(valid, [alpha / 2, 1 - alpha / 2])
        out.update(lo=float(lo), hi=float(hi))
    else:
        out.update(lo=None, hi=None)
    return out


def _min_valid(n_boot: int, fraction: float) -> int:
    return max(1, int(np.ceil(fraction * n_boot)))


def _clean(x) -> float | None:
    return None if x is None or np.isnan(x) else float(x)


def bootstrap_ci(
    y_true, scores, threshold: float, proba=None, groups=None,
    n_boot: int = DEFAULT_N_BOOT, alpha: float = 0.05, seed: int = DEFAULT_SEED,
    min_valid_fraction: float = 0.95, metrics=BOOTSTRAP_METRICS,
) -> dict:
    """Point estimate and percentile CI for each metric.

    Returns ``{"config": {...}, "metrics": {name: {point, lo, hi, n_valid, n_undefined}}}``.
    ``lo``/``hi`` are ``None`` when too many resamples were undefined.
    """
    unknown = set(metrics) - set(BOOTSTRAP_METRICS)
    if unknown:
        raise ValueError(f"Unknown metrics: {sorted(unknown)}")
    if not 0 < alpha < 1:
        raise ValueError("alpha must be in (0, 1)")
    y = np.asarray(y_true)
    scorer = _Scorer(y, scores, threshold, proba)
    point = scorer(metrics=metrics)
    draws = np.array([
        [values[m] for m in metrics]
        for values in (scorer(w, metrics) for w in bootstrap_weights(len(y), groups, n_boot, seed))
    ], dtype=float)
    min_valid = _min_valid(n_boot, min_valid_fraction)
    result = {}
    for j, m in enumerate(metrics):
        result[m] = {"point": _clean(point[m]), **_interval(draws[:, j], alpha, min_valid)}
    return {"config": _config(n_boot, alpha, seed, groups, len(y), min_valid_fraction),
            "metrics": result}


def paired_difference(
    y_true, scores_a, threshold_a: float, scores_b, threshold_b: float,
    metric: str = "pr_auc", proba_a=None, proba_b=None, groups=None,
    n_boot: int = DEFAULT_N_BOOT, alpha: float = 0.05, seed: int = DEFAULT_SEED,
    min_valid_fraction: float = 0.95,
) -> dict:
    """CI for ``metric(A) - metric(B)`` with both models scored on the SAME resamples.

    An interval containing 0 means the test set does not distinguish the models on
    that metric; it is not proof that they are equivalent.
    """
    if metric not in BOOTSTRAP_METRICS:
        raise ValueError(f"Unknown metric: {metric}")
    y = np.asarray(y_true)
    a, b = _Scorer(y, scores_a, threshold_a, proba_a), _Scorer(y, scores_b, threshold_b, proba_b)
    point = a(metrics=(metric,))[metric] - b(metrics=(metric,))[metric]
    diffs = np.array([
        a(w, (metric,))[metric] - b(w, (metric,))[metric]
        for w in bootstrap_weights(len(y), groups, n_boot, seed)
    ], dtype=float)
    return {"metric": metric, "point": _clean(point),
            **_interval(diffs, alpha, _min_valid(n_boot, min_valid_fraction)),
            "config": _config(n_boot, alpha, seed, groups, len(y), min_valid_fraction)}


def _config(n_boot, alpha, seed, groups, n_rows, min_valid_fraction) -> dict:
    n_groups = n_rows if groups is None else int(np.unique(np.asarray(groups)).size)
    return {"method": "percentile", "resampling": "cluster" if groups is not None else "row",
            "n_boot": n_boot, "alpha": alpha, "seed": seed, "n_rows": n_rows,
            "n_groups": n_groups, "min_valid_fraction": min_valid_fraction}
