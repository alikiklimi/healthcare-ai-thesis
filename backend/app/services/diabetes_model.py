"""Inference service for the Experiment 0 Pima proof-of-concept classifier.

Behaviour is intentionally identical to the original PoC: the zero-to-missing
step is still applied here, outside the serialized pipeline, because the
historical artifact was trained that way. A later milestone moves this step
inside the pipeline for new formal experiments.
"""
import logging
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from app.core.config import DEFAULT_DIABETES_MODEL_PATH

logger = logging.getLogger(__name__)

# Kept for backward compatibility; the API passes the configured path.
MODEL_PATH = DEFAULT_DIABETES_MODEL_PATH

FEATURES = [
    "Pregnancies",
    "Glucose",
    "BloodPressure",
    "SkinThickness",
    "Insulin",
    "BMI",
    "DiabetesPedigreeFunction",
    "Age",
]

MISSING_ZERO_COLUMNS = [
    "Glucose",
    "BloodPressure",
    "SkinThickness",
    "Insulin",
    "BMI",
]


class ModelUnavailableError(RuntimeError):
    """The model artifact is missing or could not be loaded."""


@lru_cache
def load_model(path: Path = MODEL_PATH) -> Any:
    """Load the trusted, locally trained model once per path.

    Only load artifacts produced locally by this project's training code;
    joblib files can execute arbitrary code when deserialized.
    """
    if not path.is_file():
        raise ModelUnavailableError(f"Model artifact not found: {path}")
    try:
        return joblib.load(path)
    except Exception as exc:  # corrupted file, incompatible library version, ...
        logger.exception("Failed to load diabetes model from %s", path)
        raise ModelUnavailableError("Model artifact could not be loaded") from exc


def to_feature_frame(measurements: dict) -> pd.DataFrame:
    """Build the single-row model input, matching the PoC training preprocessing."""
    features = pd.DataFrame([measurements], columns=FEATURES)
    # Zero means "not measured" for these columns in the Pima data.
    features[MISSING_ZERO_COLUMNS] = features[MISSING_ZERO_COLUMNS].replace(0, np.nan)
    return features


def predict_diabetes(measurements: dict, model_path: Path = MODEL_PATH) -> dict:
    """Run the experimental Pima diabetes classifier."""
    model = load_model(model_path)
    features = to_feature_frame(measurements)

    prediction = int(model.predict(features)[0])
    probabilities = model.predict_proba(features)[0]
    positive_index = list(model.classes_).index(1)
    positive_score = float(probabilities[positive_index])

    return {
        "predicted_class": prediction,
        "positive_class_score": positive_score,
        "model_name": "Pima Logistic Regression",
        "model_version": "poc-0.1",
        "disclaimer": (
            "Educational research prototype only. "
            "Not a medical diagnosis."
        ),
    }
