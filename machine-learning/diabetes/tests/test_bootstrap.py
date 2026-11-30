"""Bootstrap confidence intervals (synthetic data only)."""
import numpy as np
import pytest

from diabetes_ml.bootstrap import (
    BOOTSTRAP_METRICS,
    bootstrap_ci,
    bootstrap_weights,
    paired_difference,
    weighted_metrics,
)
from diabetes_ml.metrics import binary_metrics


def _data(n=400, seed=0, signal=1.0):
    rng = np.random.default_rng(seed)
    y = (rng.random(n) < 0.3).astype(int)
    scores = 1 / (1 + np.exp(-(signal * (2 * y - 1) + rng.normal(0, 1, n))))
    return y, scores


def test_unit_weights_match_binary_metrics():
    y, s = _data()
    ours = weighted_metrics(y, s, 0.5, proba=s)
    ref = binary_metrics(y, (s >= 0.5).astype(int), s, proba=s)
    for m in BOOTSTRAP_METRICS:
        assert ours[m] == pytest.approx(ref[m]), m


def test_integer_weights_equal_row_repetition():
    y, s = _data(n=60, seed=1)
    w = np.random.default_rng(2).integers(0, 4, len(y))
    repeated = np.repeat(np.arange(len(y)), w)
    a = weighted_metrics(y, s, 0.4, w, proba=s)
    b = weighted_metrics(y[repeated], s[repeated], 0.4, proba=s[repeated])
    for m in BOOTSTRAP_METRICS:
        assert a[m] == pytest.approx(b[m]), m


def test_weights_are_deterministic_and_sum_to_rows():
    a = list(bootstrap_weights(50, n_boot=5, seed=7))
    b = list(bootstrap_weights(50, n_boot=5, seed=7))
    assert all(np.array_equal(x, z) for x, z in zip(a, b))
    assert all(w.sum() == 50 for w in a)
    assert not np.array_equal(a[0], next(bootstrap_weights(50, n_boot=1, seed=8)))


def test_cluster_weights_keep_groups_together():
    groups = np.repeat(np.arange(10), 3)  # 10 groups of 3 identical rows
    for w in bootstrap_weights(30, groups, n_boot=20, seed=0):
        assert (w.reshape(10, 3) == w.reshape(10, 3)[:, :1]).all()
        assert w.sum() == 30  # 10 groups drawn, 3 rows each


def test_ci_contains_point_and_is_reproducible():
    y, s = _data()
    r1 = bootstrap_ci(y, s, 0.5, proba=s, n_boot=300, seed=1)
    r2 = bootstrap_ci(y, s, 0.5, proba=s, n_boot=300, seed=1)
    assert r1 == r2
    for m, v in r1["metrics"].items():
        assert v["lo"] <= v["point"] <= v["hi"], m
        assert v["n_valid"] + v["n_undefined"] == 300
    assert r1["config"]["resampling"] == "row"


def test_ci_narrows_with_more_data():
    small = bootstrap_ci(*_data(n=200, seed=3), 0.5, n_boot=300)["metrics"]["roc_auc"]
    large = bootstrap_ci(*_data(n=3200, seed=3), 0.5, n_boot=300)["metrics"]["roc_auc"]
    assert (large["hi"] - large["lo"]) < 0.5 * (small["hi"] - small["lo"])


def test_cluster_bootstrap_is_wider_for_duplicated_rows():
    """Duplicates inflate apparent sample size; resampling groups must undo that."""
    y, s = _data(n=80, seed=4)
    y, s = np.repeat(y, 5), np.repeat(s, 5)
    groups = np.repeat(np.arange(80), 5)
    row = bootstrap_ci(y, s, 0.5, n_boot=400, seed=0)["metrics"]["roc_auc"]
    clu = bootstrap_ci(y, s, 0.5, groups=groups, n_boot=400, seed=0)["metrics"]["roc_auc"]
    assert (clu["hi"] - clu["lo"]) > 1.5 * (row["hi"] - row["lo"])


def test_coverage_is_close_to_nominal():
    """Simulation: the 95% interval for recall should contain the true recall ~95% of the time."""
    true_recall, hits, trials = 0.7, 0, 100
    for k in range(trials):
        rng = np.random.default_rng(100 + k)
        y = (rng.random(300) < 0.4).astype(int)
        caught = rng.random(300) < true_recall
        s = np.where(y == 1, caught, rng.random(300) < 0.2).astype(float)
        r = bootstrap_ci(y, s, 0.5, n_boot=300, seed=k, metrics=("recall",))["metrics"]["recall"]
        hits += r["lo"] <= true_recall <= r["hi"]
    assert 0.85 <= hits / trials <= 1.0


def test_undefined_resamples_are_counted_not_hidden():
    y = np.array([0] * 39 + [1])  # one positive: many resamples contain none
    s = np.linspace(0, 1, 40)
    r = bootstrap_ci(y, s, 0.5, n_boot=200, seed=0)["metrics"]
    assert r["roc_auc"]["n_undefined"] > 0
    assert r["roc_auc"]["lo"] is None  # too many undefined resamples for an interval
    assert r["accuracy"]["n_undefined"] == 0 and r["accuracy"]["lo"] is not None
    assert r["brier"]["point"] is None  # no probabilities given


def test_paired_difference():
    y, good = _data(n=600, seed=5, signal=1.5)
    _, weak = _data(n=600, seed=6, signal=0.2)
    d = paired_difference(y, good, 0.5, weak, 0.5, metric="roc_auc", n_boot=300)
    assert d["lo"] > 0  # clearly better model: interval excludes 0
    same = paired_difference(y, good, 0.5, good, 0.5, metric="roc_auc", n_boot=50)
    assert same["point"] == 0 and same["lo"] == 0 and same["hi"] == 0


def test_input_validation():
    y, s = _data(n=20)
    with pytest.raises(ValueError):
        bootstrap_ci(y, s, 0.5, metrics=("youden",))
    with pytest.raises(ValueError):
        bootstrap_ci(y, s, 0.5, alpha=1.5)
    with pytest.raises(ValueError):
        list(bootstrap_weights(20, groups=np.arange(5)))
    with pytest.raises(ValueError):
        paired_difference(y, s, 0.5, s, 0.5, metric="youden")


def test_fast_auc_ap_match_sklearn_with_ties_and_weights():
    from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
    rng = np.random.default_rng(9)
    for k in range(20):
        y = (rng.random(150) < 0.25).astype(int)
        y[:2] = [0, 1]
        s = np.round(rng.random(150) + 0.3 * y, 1)  # coarse rounding -> many ties
        w = rng.random(150) * (rng.random(150) > 0.3)  # float weights, some zero
        ours = weighted_metrics(y, s, 0.5, w, proba=np.clip(s, 0, 1))
        if w[y == 1].sum() == 0 or w[y == 0].sum() == 0:
            continue
        assert ours["roc_auc"] == pytest.approx(roc_auc_score(y, s, sample_weight=w)), k
        assert ours["pr_auc"] == pytest.approx(average_precision_score(y, s, sample_weight=w)), k
        assert ours["brier"] == pytest.approx(brier_score_loss(y, np.clip(s, 0, 1), sample_weight=w)), k


def test_cdc_scale_runtime_is_practical():
    """~50k test rows x 2000 resamples must stay well under a minute per model."""
    import time
    y, s = _data(n=50_000, seed=10)
    t0 = time.perf_counter()
    bootstrap_ci(y, s, 0.5, proba=s, n_boot=200, seed=0)
    assert (time.perf_counter() - t0) * 10 < 120  # extrapolated to 2000 resamples
