import numpy as np
import pandas as pd
import pytest

from diabetes_ml.datasets import load_dataset
from diabetes_ml.metrics import binary_metrics
from diabetes_ml.splits import dev_test_split, fingerprint, make_groups, outer_cv_splits


def _row_keys(X):
    return pd.util.hash_pandas_object(X, index=False).to_numpy()


def test_duplicates_never_straddle_dev_and_test(early_root):
    root, spec = early_root
    X, y, _ = load_dataset(spec, root)
    assert X.duplicated().sum() > 0  # fixture really has duplicates
    groups = make_groups(X, True)
    dev, test = dev_test_split(y, groups, seed=1)
    assert set(_row_keys(X.iloc[dev])).isdisjoint(_row_keys(X.iloc[test]))
    assert len(set(dev) | set(test)) == len(X) and not set(dev) & set(test)


def test_duplicates_never_straddle_cv_folds(early_root):
    root, spec = early_root
    X, y, _ = load_dataset(spec, root)
    groups = make_groups(X, True)
    for _, _, tr, va in outer_cv_splits(y, groups, seed=3, n_splits=4, n_repeats=2):
        assert set(_row_keys(X.iloc[tr])).isdisjoint(_row_keys(X.iloc[va]))


def test_ungrouped_mode_gives_one_group_per_row():
    X = pd.DataFrame({"a": [1, 1, 2]})
    assert list(make_groups(X, False)) == [0, 1, 2]
    g = make_groups(X, True)
    assert g[0] == g[1] != g[2]


def test_split_is_deterministic_and_stratified(pima_root):
    root, spec = pima_root
    X, y, _ = load_dataset(spec, root)
    g = make_groups(X, True)
    a, b = dev_test_split(y, g, seed=7), dev_test_split(y, g, seed=7)
    assert fingerprint(a[1]) == fingerprint(b[1])
    assert fingerprint(a[1]) != fingerprint(dev_test_split(y, g, seed=8)[1])
    assert abs(y.iloc[a[1]].mean() - y.mean()) < 0.1
    assert 0.15 < len(a[1]) / len(y) < 0.25


def test_fingerprint_ignores_order():
    assert fingerprint(np.array([3, 1, 2])) == fingerprint(np.array([1, 2, 3]))


def test_binary_metrics_known_values():
    y_true = [0, 0, 0, 0, 1, 1]
    y_pred = [0, 0, 1, 0, 1, 0]
    scores = [0.1, 0.2, 0.7, 0.3, 0.9, 0.4]
    m = binary_metrics(y_true, y_pred, scores, proba=scores)
    assert m["confusion_matrix"] == [[3, 1], [1, 1]]
    assert m["recall"] == pytest.approx(0.5)
    assert m["specificity"] == pytest.approx(0.75)
    assert m["precision"] == pytest.approx(0.5)
    assert m["accuracy"] == pytest.approx(4 / 6)
    assert m["prevalence"] == pytest.approx(2 / 6)
    assert m["brier"] is not None


def test_brier_is_none_without_probabilities():
    m = binary_metrics([0, 1, 0, 1], [0, 1, 0, 0], [-1.0, 2.0, -0.5, 0.1])
    assert m["brier"] is None and m["roc_auc"] == 1.0
