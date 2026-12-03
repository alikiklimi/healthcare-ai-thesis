"""Inference for the D5 Pima logistic regression (WP4, decision #40).

The model is shipped as plain JSON parameters (median imputation, standard
scaling and logistic-regression coefficients per feature), exported by
``machine-learning/diabetes`` (``diabetes_ml.export_app params``) and checked
there against scikit-learn. Loading JSON cannot execute code, unlike
pickle/joblib. The same formula runs in the browser for the static demo
(``frontend/src/lib/pimaModel.ts``).
"""
import json
import logging
import math
from functools import lru_cache
from pathlib import Path

from app.core.config import DEFAULT_DIABETES_D5_PARAMS_PATH
from app.services.diabetes_model import FEATURES, MISSING_ZERO_COLUMNS, ModelUnavailableError

logger = logging.getLogger(__name__)

DISCLAIMER = (
    "Educational research prototype only. Not a medical diagnosis. "
    "The score is an uncalibrated model output, not a risk estimate."
)


def _finite(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def validate_params(params: object) -> dict:
    """Check the exported structure strictly; raise ValueError if anything is off."""
    if not isinstance(params, dict):
        raise ValueError("parameters must be an object")
    if not (_finite(params.get("intercept")) and isinstance(params.get("model_name"), str)
            and isinstance(params.get("model_version"), str)):
        raise ValueError("missing intercept, model_name or model_version")
    features = params.get("features")
    if not isinstance(features, list) or [f.get("name") for f in features if isinstance(f, dict)] != FEATURES:
        raise ValueError("features must be the 8 Pima features in order")
    for f in features:
        if not all(_finite(f.get(k)) for k in ("median", "mean", "scale", "coef")) or f["scale"] <= 0:
            raise ValueError(f"invalid numbers for {f['name']}")
        if f.get("zero_is_missing") is not (f["name"] in MISSING_ZERO_COLUMNS):
            raise ValueError(f"unexpected zero_is_missing for {f['name']}")
    return params


@lru_cache
def load_params(path: Path = DEFAULT_DIABETES_D5_PARAMS_PATH) -> dict:
    """Load and validate once per path. A missing or invalid file is never cached."""
    if not path.is_file():
        raise ModelUnavailableError(f"D5 parameters not found: {path}")
    try:
        return validate_params(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError) as exc:
        logger.exception("Invalid D5 diabetes parameters at %s", path)
        raise ModelUnavailableError("D5 parameters could not be loaded") from exc


def log_odds(params: dict, measurements: dict) -> float:
    z = params["intercept"]
    for f in params["features"]:
        x = float(measurements[f["name"]])
        if f["zero_is_missing"] and x == 0:
            x = f["median"]  # 0 = not measured, imputed with the development-row median
        z += f["coef"] * (x - f["mean"]) / f["scale"]
    return z


def predict_diabetes_d5(measurements: dict, params_path: Path = DEFAULT_DIABETES_D5_PARAMS_PATH) -> dict:
    params = load_params(params_path)
    z = log_odds(params, measurements)
    return {
        "predicted_class": int(z > 0),  # same rule as scikit-learn's predict()
        "positive_class_score": 1.0 / (1.0 + math.exp(-z)),
        "model_name": params["model_name"],
        "model_version": params["model_version"],
        "disclaimer": DISCLAIMER,
    }
