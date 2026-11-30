"""Diabetes endpoint and service tests.

These use a tiny SYNTHETIC model built in a temp directory, with the same
pipeline structure as the Experiment 0 PoC. No real dataset or committed model
binary is needed, and no score here means anything medically.
"""
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.core.config import DEFAULT_DIABETES_MODEL_PATH, Settings
from app.main import create_app
from app.services import diabetes_model as svc

VALID_INPUT = {
    "Pregnancies": 2,
    "Glucose": 135,
    "BloodPressure": 78,
    "SkinThickness": 25,
    "Insulin": 110,
    "BMI": 28.5,
    "DiabetesPedigreeFunction": 0.45,
    "Age": 35,
}
RESPONSE_KEYS = {"predicted_class", "positive_class_score", "model_name", "model_version", "disclaimer"}


def _build_synthetic_model() -> Pipeline:
    """Same structure as train_pima.py, fitted on random synthetic rows."""
    rng = np.random.default_rng(0)
    n = 200
    X = pd.DataFrame({c: rng.uniform(1, 150, n) for c in svc.FEATURES})
    y = (X["Glucose"] > 75).astype(int)
    X[svc.MISSING_ZERO_COLUMNS] = X[svc.MISSING_ZERO_COLUMNS].replace(0, np.nan)
    other = [c for c in svc.FEATURES if c not in svc.MISSING_ZERO_COLUMNS]
    preprocessing = ColumnTransformer([
        ("medical", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]),
         svc.MISSING_ZERO_COLUMNS),
        ("other", StandardScaler(), other),
    ])
    return Pipeline([("preprocessing", preprocessing), ("classifier", LogisticRegression(max_iter=1000))]).fit(X, y)


@pytest.fixture(autouse=True)
def _clear_model_cache():
    svc.load_model.cache_clear()
    yield
    svc.load_model.cache_clear()


@pytest.fixture(scope="module")
def synthetic_model() -> Pipeline:
    return _build_synthetic_model()


@pytest.fixture
def model_path(tmp_path: Path, synthetic_model: Pipeline) -> Path:
    path = tmp_path / "diabetes_model.joblib"
    joblib.dump(synthetic_model, path)
    return path


def _client(model_path: Path) -> TestClient:
    settings = Settings(_env_file=None, environment="test", diabetes_model_path=model_path)
    return TestClient(create_app(settings))


# ── API ──────────────────────────────────────────────────────────────────────

def test_predict_returns_503_when_model_missing(tmp_path: Path):
    response = _client(tmp_path / "absent.joblib").post("/api/v1/diabetes/predict", json=VALID_INPUT)
    assert response.status_code == 503
    detail = response.json()["detail"]
    assert "not available" in detail
    assert str(tmp_path) not in detail  # no filesystem paths leaked to clients


def test_predict_returns_503_when_model_file_is_corrupt(tmp_path: Path):
    path = tmp_path / "corrupt.joblib"
    path.write_bytes(b"not a joblib file")
    assert _client(path).post("/api/v1/diabetes/predict", json=VALID_INPUT).status_code == 503


def test_predict_with_model_keeps_response_contract(model_path: Path):
    response = _client(model_path).post("/api/v1/diabetes/predict", json=VALID_INPUT)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == RESPONSE_KEYS
    assert body["predicted_class"] in (0, 1)
    assert 0.0 <= body["positive_class_score"] <= 1.0
    assert body["model_version"] == "poc-0.1"
    assert "Not a medical diagnosis" in body["disclaimer"]


@pytest.mark.parametrize("field,value", [("Age", 0), ("Glucose", -1), ("BMI", 500)])
def test_predict_rejects_out_of_range_input(model_path: Path, field: str, value: float):
    response = _client(model_path).post("/api/v1/diabetes/predict", json={**VALID_INPUT, field: value})
    assert response.status_code == 422


def test_predict_rejects_missing_field(model_path: Path):
    payload = {k: v for k, v in VALID_INPUT.items() if k != "Insulin"}
    assert _client(model_path).post("/api/v1/diabetes/predict", json=payload).status_code == 422


def test_default_model_path_is_unchanged():
    assert Settings(_env_file=None).diabetes_model_path == DEFAULT_DIABETES_MODEL_PATH
    assert DEFAULT_DIABETES_MODEL_PATH.parts[-2:] == ("models", "diabetes_model.joblib")
    assert DEFAULT_DIABETES_MODEL_PATH.parent.parent.name == "backend"


# ── Service ──────────────────────────────────────────────────────────────────

def test_zero_to_missing_only_affects_listed_columns():
    frame = svc.to_feature_frame({c: 0 for c in svc.FEATURES})
    assert list(frame.columns) == svc.FEATURES
    for column in svc.FEATURES:
        if column in svc.MISSING_ZERO_COLUMNS:
            assert np.isnan(frame.at[0, column]), column
        else:
            assert frame.at[0, column] == 0, column  # Pregnancies/Age/DPF zeros are real values


def test_feature_order_is_independent_of_input_key_order(model_path: Path, synthetic_model: Pipeline):
    assert list(synthetic_model.feature_names_in_) == svc.FEATURES
    shuffled = dict(reversed(list(VALID_INPUT.items())))
    assert svc.predict_diabetes(shuffled, model_path) == svc.predict_diabetes(VALID_INPUT, model_path)


def test_positive_score_uses_class_1_column(model_path: Path, synthetic_model: Pipeline):
    expected_index = list(synthetic_model.classes_).index(1)
    expected = synthetic_model.predict_proba(svc.to_feature_frame(VALID_INPUT))[0][expected_index]
    assert svc.predict_diabetes(VALID_INPUT, model_path)["positive_class_score"] == pytest.approx(expected)


def test_missing_model_is_not_cached(tmp_path: Path, synthetic_model: Pipeline):
    path = tmp_path / "late.joblib"
    with pytest.raises(svc.ModelUnavailableError):
        svc.load_model(path)
    joblib.dump(synthetic_model, path)
    assert svc.load_model(path) is not None
