"""Synthetic fixtures. No real dataset is used in tests."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from diabetes_ml.datasets import SPECS, DatasetSpec


def synthetic_pima(n: int = 160, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({
        "Pregnancies": rng.integers(0, 10, n),
        "Glucose": rng.integers(60, 200, n),
        "BloodPressure": rng.integers(40, 110, n),
        "SkinThickness": rng.integers(0, 50, n),
        "Insulin": rng.integers(0, 300, n),
        "BMI": rng.uniform(18, 45, n).round(1),
        "DiabetesPedigreeFunction": rng.uniform(0.1, 2.0, n).round(3),
        "Age": rng.integers(21, 80, n),
    })
    df.loc[rng.choice(n, n // 8, replace=False), "Insulin"] = 0
    noise = rng.normal(0, 15, n)
    df["Outcome"] = ((df["Glucose"] + noise) > 135).astype(int)
    return df


def synthetic_early_stage(n_unique: int = 60, seed: int = 1) -> pd.DataFrame:
    """Early-Stage-shaped data WITH exact duplicate rows, like the real file."""
    rng = np.random.default_rng(seed)
    spec = SPECS["early_stage"]
    symptoms = spec.features[2:]
    df = pd.DataFrame({"Age": rng.integers(20, 80, n_unique),
                       "Gender": rng.choice(["Male", "Female"], n_unique)})
    for s in symptoms:
        df[s] = rng.choice(["Yes", "No"], n_unique)
    df["class"] = np.where((df["Polyuria"] == "Yes") | (df["Polydipsia"] == "Yes"), "Positive", "Negative")
    dupes = df.sample(n=n_unique // 2, random_state=seed)  # half the rows get a copy
    return pd.concat([df, dupes], ignore_index=True)


@pytest.fixture
def pima_root(tmp_path: Path) -> tuple[Path, DatasetSpec]:
    df = synthetic_pima()
    spec = replace(SPECS["pima"], sha256=None, expected_rows=len(df))
    path = tmp_path / spec.relative_path
    path.parent.mkdir(parents=True)
    df.to_csv(path, header=False, index=False)
    return tmp_path, spec


@pytest.fixture
def early_root(tmp_path: Path) -> tuple[Path, DatasetSpec]:
    df = synthetic_early_stage()
    spec = replace(SPECS["early_stage"], sha256=None, expected_rows=len(df))
    path = tmp_path / spec.relative_path
    path.parent.mkdir(parents=True)
    df.to_csv(path, index=False)
    return tmp_path, spec
