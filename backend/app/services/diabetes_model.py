from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd


MODEL_PATH = (
    Path(__file__).resolve().parents[2]
    / "models"
    / "diabetes_model.joblib"
)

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


@lru_cache
def load_model():
    """Load the trusted, locally trained model once."""
    return joblib.load(MODEL_PATH)


def predict_diabetes(measurements: dict):
    """Run the experimental Pima diabetes classifier."""

    model = load_model()

    # Convert incoming data into a DataFrame.
    features = pd.DataFrame(
        [measurements],
        columns=FEATURES,
    )

    # Match the preprocessing used during training.
    features[MISSING_ZERO_COLUMNS] = (
        features[MISSING_ZERO_COLUMNS]
        .replace(0, np.nan)
    )

    prediction = int(model.predict(features)[0])

    probabilities = model.predict_proba(features)[0]

    positive_index = list(model.classes_).index(1)

    positive_score = float(
        probabilities[positive_index]
    )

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