"""Experiment 0 — Pima Logistic Regression proof of concept (historical).

This is the training code behind the historical Experiment 0 result
(accuracy 0.7078, confusion matrix [[82, 18], [27, 27]]); see
docs/experiments/EXPERIMENT_000_PIMA_POC.md. The immutable original is commit
e2f368a (machine-learning/diabetes/training/train_pima.py).

Changes from the original, none of which alter the fitted model or metrics
(verified 2026-11-30 by reproduction):
- removed the unused ``import probability`` (an unrelated PyPI package);
- input/output paths come from the command line instead of the working directory;
- the CSV schema is checked explicitly (headerless vs headered, column count);
- code wrapped in functions so it can be tested; library versions and the
  artifact's SHA-256 are printed for provenance.

The zero-to-missing step deliberately stays OUTSIDE the serialized pipeline to
match the deployed PoC artifact. New formal experiments use the benchmark
harness, where it lives inside the pipeline.

Usage (from the repository root):
    python machine-learning/diabetes/training/train_pima.py \\
        --data data/raw/pima/pima-indians-diabetes.csv
"""
import argparse
import hashlib
import platform
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUT = REPO_ROOT / "backend" / "models" / "diabetes_model.joblib"

COLUMNS = [
    "Pregnancies",
    "Glucose",
    "BloodPressure",
    "SkinThickness",
    "Insulin",
    "BMI",
    "DiabetesPedigreeFunction",
    "Age",
    "Outcome",
]

MISSING_ZERO_COLS = ["Glucose", "BloodPressure", "SkinThickness", "Insulin", "BMI"]
OTHER_COLS = ["Pregnancies", "DiabetesPedigreeFunction", "Age"]

# Experiment 0 settings — do not change; they define the historical run.
TEST_SIZE = 0.2
RANDOM_STATE = 42


class SchemaError(ValueError):
    """The CSV does not match the expected Pima schema."""


def load_pima(path: Path, header: str = "none") -> pd.DataFrame:
    """Load the Pima CSV with an explicit header mode ('none' or 'present')."""
    if not path.is_file():
        raise FileNotFoundError(
            f"Pima CSV not found: {path}\n"
            "Place the approved file at data/raw/pima/pima-indians-diabetes.csv "
            "(see docs/claude/DATASET_REGISTRY.md) or pass --data."
        )
    if header == "none":
        df = pd.read_csv(path, header=None)
        if df.shape[1] != len(COLUMNS):
            raise SchemaError(f"Expected {len(COLUMNS)} columns, found {df.shape[1]}")
        if not all(pd.api.types.is_numeric_dtype(t) for t in df.dtypes):
            raise SchemaError(
                "Non-numeric values found. If the file has a header row, use --header present."
            )
        df.columns = COLUMNS
    elif header == "present":
        df = pd.read_csv(path)
        if list(df.columns) != COLUMNS:
            raise SchemaError(f"Header must be exactly {COLUMNS}, found {list(df.columns)}")
    else:
        raise ValueError("header must be 'none' or 'present'")

    if not set(df["Outcome"].unique()) <= {0, 1}:
        raise SchemaError("Outcome must contain only 0 and 1")
    return df


def train(df: pd.DataFrame) -> tuple[Pipeline, dict]:
    """Fit the Experiment 0 pipeline exactly as originally written."""
    X = df.drop("Outcome", axis=1)
    y = df["Outcome"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y
    )

    X_train = X_train.copy()
    X_test = X_test.copy()
    X_train[MISSING_ZERO_COLS] = X_train[MISSING_ZERO_COLS].replace(0, np.nan)
    X_test[MISSING_ZERO_COLS] = X_test[MISSING_ZERO_COLS].replace(0, np.nan)

    preprocessing = ColumnTransformer([
        (
            "medical",
            Pipeline([
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
            ]),
            MISSING_ZERO_COLS,
        ),
        ("other", StandardScaler(), OTHER_COLS),
    ])

    model = Pipeline([
        ("preprocessing", preprocessing),
        ("classifier", LogisticRegression(max_iter=1000)),
    ])
    model.fit(X_train, y_train)

    predictions = model.predict(X_test)
    report = {
        "accuracy": accuracy_score(y_test, predictions),
        "confusion_matrix": confusion_matrix(y_test, predictions).tolist(),
        "classification_report": classification_report(y_test, predictions),
        "n_train": len(X_train),
        "n_test": len(X_test),
    }
    return model, report


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, required=True, help="Path to the Pima CSV")
    parser.add_argument("--header", choices=["none", "present"], default="none",
                        help="Whether the CSV has a header row (default: none)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT,
                        help=f"Where to save the model (default: {DEFAULT_OUT})")
    args = parser.parse_args(argv)

    try:
        df = load_pima(args.data, args.header)
    except (FileNotFoundError, SchemaError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"Loaded {len(df)} rows from {args.data} (sha256 {sha256(args.data)})")
    print(
        f"python {platform.python_version()} | scikit-learn {sklearn.__version__} | "
        f"numpy {np.__version__} | pandas {pd.__version__} | joblib {joblib.__version__}"
    )

    model, report = train(df)

    print(f"Train/test: {report['n_train']}/{report['n_test']}")
    print("Accuracy:", report["accuracy"])
    print(report["classification_report"])
    print(np.array(report["confusion_matrix"]))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, args.out)
    print(f"Model saved to {args.out} (sha256 {sha256(args.out)})")
    print("Research prototype only. Not a medical diagnosis.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
