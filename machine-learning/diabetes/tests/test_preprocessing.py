import joblib
import numpy as np
import pandas as pd
import pytest
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from diabetes_ml.datasets import SPECS
from diabetes_ml.preprocessing import ZeroToMissing, build_preprocessor

from conftest import synthetic_pima

ZERO_COLS = SPECS["pima"].zero_as_missing


def _X():
    return synthetic_pima().drop(columns="Outcome").astype(float)


def test_zero_to_missing_only_touches_listed_columns():
    X = pd.DataFrame({c: [0.0, 1.0] for c in SPECS["pima"].features})
    out = ZeroToMissing(ZERO_COLS).fit(X).transform(X)
    for c in X.columns:
        assert out[c].isna().iloc[0] == (c in ZERO_COLS), c
    assert X.iloc[0].eq(0).all()  # input not mutated


def test_zero_to_missing_rejects_reordered_columns():
    X = _X()
    t = ZeroToMissing(ZERO_COLS).fit(X)
    with pytest.raises(ValueError, match="order"):
        t.transform(X[list(reversed(X.columns))])


def test_imputation_statistics_come_from_training_rows_only():
    X = _X()
    train, other = X.iloc[:100], X.iloc[100:].copy()
    other["Glucose"] = 10_000.0  # would shift the median if it leaked in
    pre = build_preprocessor(ZERO_COLS).fit(train)
    expected = train["Glucose"].replace(0, np.nan).median()
    col = list(X.columns).index("Glucose")
    assert pre.named_steps["impute"].statistics_[col] == pytest.approx(expected)


def test_harness_pipeline_matches_experiment0_transform():
    """Train-vs-inference equivalence: in-pipeline zero handling == Exp 0 external step."""
    X = _X()
    exp0_input = X.copy()
    exp0_input[list(ZERO_COLS)] = exp0_input[list(ZERO_COLS)].replace(0, np.nan)
    exp0 = Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]).fit(exp0_input)
    harness = build_preprocessor(ZERO_COLS).fit(X)
    np.testing.assert_allclose(harness.transform(X), exp0.transform(exp0_input))


def test_serialized_pipeline_round_trip_keeps_zero_handling(tmp_path):
    X, y = _X(), synthetic_pima()["Outcome"]
    model = Pipeline([("preprocess", build_preprocessor(ZERO_COLS)), ("model", LogisticRegression())]).fit(X, y)
    path = tmp_path / "m.joblib"
    joblib.dump(model, path)
    loaded = joblib.load(path)  # created by this test: trusted
    raw_row = X.iloc[[0]].assign(Insulin=0.0)  # raw zero, no external preprocessing
    np.testing.assert_allclose(loaded.predict_proba(raw_row), model.predict_proba(raw_row))
    imputed = raw_row.assign(Insulin=np.nan)
    np.testing.assert_allclose(loaded.predict_proba(raw_row), loaded.predict_proba(imputed))


def test_feature_names_flow_through():
    X = _X()
    pre = build_preprocessor(ZERO_COLS).fit(X)
    assert list(pre.named_steps["zero_to_missing"].get_feature_names_out()) == list(X.columns)
