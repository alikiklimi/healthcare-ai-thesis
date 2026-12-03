"""D5 diabetes endpoint and JSON-parameter service, with SYNTHETIC parameters only.

The parity test fits a small scikit-learn pipeline of the same shape as the D5
model (zero → missing, median imputation, scaling, logistic regression) on random
rows, exports its numbers like ``diabetes_ml.export_app`` does, and checks that the
service reproduces scikit-learn. No real data or real parameters are involved.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.core.config import DEFAULT_DIABETES_D5_PARAMS_PATH, Settings
from app.main import create_app
from app.services import diabetes_d5 as svc
from app.services.diabetes_model import FEATURES, MISSING_ZERO_COLUMNS

VALID_INPUT = {"Pregnancies": 2, "Glucose": 135, "BloodPressure": 78, "SkinThickness": 25, "Insulin": 110,
               "BMI": 28.5, "DiabetesPedigreeFunction": 0.45, "Age": 35}


@pytest.fixture(autouse=True)
def _clear_cache():
    svc.load_params.cache_clear()
    yield
    svc.load_params.cache_clear()


@pytest.fixture(scope="module")
def fitted():
    rng = np.random.default_rng(0)
    X = pd.DataFrame({c: rng.uniform(1, 150, 300) for c in FEATURES})
    X.loc[rng.choice(300, 40, replace=False), "Insulin"] = 0
    y = (X["Glucose"] + rng.normal(0, 20, 300) > 75).astype(int)
    Xm = X.copy()
    Xm[MISSING_ZERO_COLUMNS] = Xm[MISSING_ZERO_COLUMNS].replace(0, np.nan)
    pipe = Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler()),
                     ("model", LogisticRegression(max_iter=1000))]).fit(Xm, y)
    imp, sc, lr = pipe.named_steps["impute"], pipe.named_steps["scale"], pipe.named_steps["model"]
    params = {"model_name": "Synthetic D5-shaped model", "model_version": "test", "intercept": float(lr.intercept_[0]),
              "features": [{"name": f, "zero_is_missing": f in MISSING_ZERO_COLUMNS, "median": float(imp.statistics_[i]),
                            "mean": float(sc.mean_[i]), "scale": float(sc.scale_[i]), "coef": float(lr.coef_[0][i])}
                           for i, f in enumerate(FEATURES)]}
    return pipe, params


@pytest.fixture
def params_path(tmp_path: Path, fitted) -> Path:
    path = tmp_path / "pima_d5_logreg.json"
    path.write_text(json.dumps(fitted[1]))
    return path


def _client(params_path: Path) -> TestClient:
    settings = Settings(_env_file=None, environment="test", diabetes_d5_params_path=params_path,
                        diabetes_model_path=params_path.parent / "absent.joblib")
    return TestClient(create_app(settings))


def test_d5_endpoint_reproduces_scikit_learn(params_path: Path, fitted):
    pipe, _ = fitted
    for row in (VALID_INPUT, {**VALID_INPUT, "Insulin": 0, "BMI": 0}):
        body = _client(params_path).post("/api/v1/diabetes/d5/predict", json=row).json()
        X = pd.DataFrame([row], columns=FEATURES).astype(float)
        X[MISSING_ZERO_COLUMNS] = X[MISSING_ZERO_COLUMNS].replace(0, np.nan)
        assert body["positive_class_score"] == pytest.approx(pipe.predict_proba(X)[0, 1], abs=1e-12)
        assert body["predicted_class"] == int(pipe.predict(X)[0])
        assert body["model_version"] == "test" and "Not a medical diagnosis" in body["disclaimer"]


def test_d5_endpoint_returns_503_without_leaking_paths(tmp_path: Path):
    response = _client(tmp_path / "absent.json").post("/api/v1/diabetes/d5/predict", json=VALID_INPUT)
    assert response.status_code == 503 and str(tmp_path) not in response.json()["detail"]


@pytest.mark.parametrize("mutate", [
    lambda p: p.update(intercept="1"),
    lambda p: p["features"].reverse(),
    lambda p: p["features"][0].update(scale=0),
    lambda p: p["features"][1].update(coef=float("nan")),
    lambda p: p["features"][0].update(zero_is_missing=True),  # Pregnancies 0 is a real value
])
def test_malformed_parameters_are_refused(tmp_path: Path, fitted, mutate):
    params = json.loads(json.dumps(fitted[1]))
    mutate(params)
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(params, allow_nan=True))
    assert _client(path).post("/api/v1/diabetes/d5/predict", json=VALID_INPUT).status_code == 503


def test_invalid_input_is_rejected_and_experiment_0_is_untouched(params_path: Path):
    client = _client(params_path)
    assert client.post("/api/v1/diabetes/d5/predict", json={**VALID_INPUT, "Age": 5}).status_code == 422
    # The Experiment 0 endpoint still uses its own (here absent) joblib artifact.
    assert client.post("/api/v1/diabetes/predict", json=VALID_INPUT).status_code == 503


def test_default_d5_path_is_git_ignored_location():
    assert Settings(_env_file=None).diabetes_d5_params_path == DEFAULT_DIABETES_D5_PARAMS_PATH
    assert DEFAULT_DIABETES_D5_PARAMS_PATH.parts[-3:] == ("backend", "models", "pima_d5_logreg.json")
