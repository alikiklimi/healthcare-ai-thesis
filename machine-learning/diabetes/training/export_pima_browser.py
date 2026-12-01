"""Export the Experiment 0 model's parameters to JSON for the static (browser) demo.

The Experiment 0 pipeline is median imputation + standard scaling + logistic
regression, so the whole fitted model is a few numbers per feature. This script
reads them from a locally trained, trusted artifact (produced by
``train_pima.py``) and writes a small JSON file the frontend evaluates in
TypeScript (``frontend/src/lib/pimaModel.ts``).

The JSON contains fitted parameters, which count as model weights under the
repository rules: it is git-ignored and must not be committed. The GitHub Pages
workflow reads it from the ``PIMA_MODEL_JSON`` repository secret.

Usage (from the repository root):
    python machine-learning/diabetes/training/export_pima_browser.py
    python machine-learning/diabetes/training/export_pima_browser.py \\
        --parity-data data/raw/pima/pima-indians-diabetes.csv --parity-out /tmp/parity.json

Only load artifacts this project trained locally: joblib files can execute
arbitrary code when deserialized.
"""
import argparse
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_MODEL = REPO_ROOT / "backend" / "models" / "diabetes_model.joblib"
DEFAULT_OUT = REPO_ROOT / "frontend" / "public" / "models" / "pima-lr.json"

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
MISSING_ZERO_COLS = ["Glucose", "BloodPressure", "SkinThickness", "Insulin", "BMI"]


def export_params(model) -> dict:
    """Flatten the fitted Experiment 0 pipeline into per-feature parameters."""
    preprocessing = model.named_steps["preprocessing"]
    classifier = model.named_steps["classifier"]
    if list(classifier.classes_) != [0, 1]:
        raise ValueError(f"Expected classes [0, 1], found {list(classifier.classes_)}")

    features: dict[str, dict] = {}
    for name, transformer, columns in preprocessing.transformers_:
        if name == "remainder":
            if transformer != "drop" and len(columns):
                raise ValueError("Unexpected remainder columns in the pipeline")
            continue
        if name == "medical":
            imputer = transformer.named_steps["imputer"]
            scaler = transformer.named_steps["scaler"]
            medians = imputer.statistics_
        elif name == "other":
            scaler = transformer
            medians = [None] * len(columns)
        else:
            raise ValueError(f"Unexpected transformer {name!r}")
        for col, median, mean, scale in zip(columns, medians, scaler.mean_, scaler.scale_):
            features[col] = {
                "zero_is_missing": col in MISSING_ZERO_COLS,
                "median": None if median is None else float(median),
                "mean": float(mean),
                "scale": float(scale),
            }

    # ColumnTransformer output order = order of transformers, then their columns.
    output_order = [c for name, _, cols in preprocessing.transformers_ if name != "remainder" for c in cols]
    for col, coef in zip(output_order, classifier.coef_[0]):
        features[col]["coef"] = float(coef)

    if set(features) != set(FEATURES):
        raise ValueError(f"Feature mismatch: {sorted(features)}")

    return {
        "model_name": "Pima Logistic Regression",
        "model_version": "poc-0.1",
        "intercept": float(classifier.intercept_[0]),
        "features": [{"name": f, **features[f]} for f in FEATURES],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--parity-data", type=Path,
                        help="Headerless Pima CSV; also write the Python model's scores for a parity check")
    parser.add_argument("--parity-out", type=Path,
                        help="Where to write the parity file (keep it outside the repository)")
    args = parser.parse_args(argv)

    if not args.model.is_file():
        print(f"error: model not found: {args.model} (run train_pima.py first)", file=sys.stderr)
        return 2
    model = joblib.load(args.model)
    params = export_params(model)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(params, indent=2) + "\n")
    print(f"Wrote {args.out}")

    if args.parity_data:
        if not args.parity_out:
            parser.error("--parity-out is required with --parity-data")
        df = pd.read_csv(args.parity_data, header=None).iloc[:, :8]
        df.columns = FEATURES
        X = df.copy()
        X[MISSING_ZERO_COLS] = X[MISSING_ZERO_COLS].replace(0, np.nan)
        rows = [
            {"input": {k: float(v) for k, v in raw.items()}, "score": float(s), "class": int(c)}
            for raw, s, c in zip(df.to_dict("records"), model.predict_proba(X)[:, 1], model.predict(X))
        ]
        args.parity_out.write_text(json.dumps(rows))
        print(f"Wrote {len(rows)} parity rows to {args.parity_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
