"""D4: threshold selection and calibration assessment (synthetic data only)."""
import json

import numpy as np
import pytest

from diabetes_ml import benchmark
from diabetes_ml.benchmark import CVConfig, run_dataset
from diabetes_ml.metrics import (
    THRESHOLD_POLICIES,
    calibration_summary,
    metrics_at_threshold,
    select_threshold,
)

FAST = CVConfig(outer_splits=3, outer_repeats=1, inner_splits=2)


def test_recall_policy_returns_highest_threshold_meeting_target():
    y = np.array([0, 0, 0, 0, 1, 1, 1, 1, 1])
    s = np.array([0.1, 0.2, 0.3, 0.6, 0.4, 0.5, 0.7, 0.8, 0.9])
    t = select_threshold(y, s, "recall_0.80")
    assert t == pytest.approx(0.5)  # 0.5 catches 4/5 = 0.80; 0.7 would catch only 3/5
    m = metrics_at_threshold(y, s, t)
    assert m["recall"] == pytest.approx(0.8) and m["specificity"] == pytest.approx(0.75)


def test_max_f1_policy_matches_brute_force():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, 200)
    s = y * 0.3 + rng.random(200)
    t = select_threshold(y, s, "max_f1")
    best = max(metrics_at_threshold(y, s, c)["f1"] for c in np.unique(s))
    assert metrics_at_threshold(y, s, t)["f1"] == pytest.approx(best)


def test_policies_work_on_decision_values_and_constant_scores():
    y = np.array([0, 1, 0, 1])
    assert select_threshold(y, np.array([-2.0, 1.5, -0.5, 0.3]), "recall_0.80") == pytest.approx(0.3)
    constant = np.full(4, 0.4)
    for policy in THRESHOLD_POLICIES:
        assert metrics_at_threshold(y, constant, select_threshold(y, constant, policy))["recall"] == 1.0


def test_unknown_policy_rejected():
    with pytest.raises(ValueError):
        select_threshold([0, 1], [0.1, 0.9], "youden")


def test_calibration_summary_perfect_and_miscalibrated():
    y = np.array([0] * 9 + [1] * 1 + [0] * 1 + [1] * 9)
    p = np.array([0.1] * 10 + [0.9] * 10)
    perfect = calibration_summary(y, p)
    assert perfect["ece"] == pytest.approx(0.0)
    assert sum(b["n"] for b in perfect["bins"]) == 20
    shifted = calibration_summary(y, np.clip(p + 0.05, 0, 1))
    assert shifted["ece"] == pytest.approx(0.05)
    assert calibration_summary(np.array([0, 1]), np.array([1.0, 1.0]))["bins"][-1]["n"] == 2  # p=1 in last bin


def test_thresholds_are_selected_from_training_rows_only(pima_root, tmp_path, monkeypatch):
    root, spec = pima_root
    calls = []
    real = benchmark.select_threshold

    def spy(y_true, scores, policy):
        calls.append(len(y_true))
        return real(y_true, scores, policy)

    monkeypatch.setattr(benchmark, "select_threshold", spy)
    path = run_dataset(spec.id, root, tmp_path / "r", ("logreg",), seed=3, n_jobs=1, spec=spec, cfg=FAST)
    report = json.loads(path.read_text())
    n_train = [f["n_train"] for f in report["results"][0]["folds"]]
    assert calls == [n for n in n_train for _ in THRESHOLD_POLICIES]


def test_report_contains_thresholded_and_calibration(pima_root, tmp_path):
    root, spec = pima_root
    path = run_dataset(spec.id, root, tmp_path / "r", ("logreg", "svm"), seed=3, n_jobs=1, spec=spec, cfg=FAST)
    report = json.loads(path.read_text())
    assert report["cv"]["threshold_policies"] == list(THRESHOLD_POLICIES)
    by_model = {r["model"]: r["summary"] for r in report["results"]}
    for policy in THRESHOLD_POLICIES:
        t = by_model["logreg"]["thresholded"][policy]
        assert 0 <= t["threshold"]["mean"] <= 1 and 0 <= t["recall"]["mean"] <= 1
        assert sum(map(sum, t["pooled_confusion_matrix"])) == report["dataset"]["dev_rows"]
    assert by_model["logreg"]["calibration"]["ece"]["mean"] >= 0
    assert by_model["svm"]["calibration"] is None  # no probabilities
    md = path.with_suffix(".md").read_text()
    assert "## Threshold policy `recall_0.80`" in md and "## Calibration" in md


def test_recall_policy_targets_recall_in_both_directions(pima_root, tmp_path):
    """The policy moves the threshold toward ~0.80 recall: it LOWERS recall (gaining
    specificity) when the default threshold already exceeds the target, as on this
    easy synthetic data, and raises it otherwise. Validation recall is near, not
    guaranteed at, the target, because the threshold was set on training rows."""
    root, spec = pima_root
    report = json.loads(run_dataset(spec.id, root, tmp_path / "r", ("logreg",), seed=3, n_jobs=1,
                                    spec=spec, cfg=FAST).read_text())
    s = report["results"][0]["summary"]
    tuned = s["thresholded"]["recall_0.80"]
    assert s["recall"]["mean"] > 0.9  # default threshold overshoots on this data
    assert abs(tuned["recall"]["mean"] - 0.80) < 0.15
    assert tuned["specificity"]["mean"] >= s["specificity"]["mean"]
