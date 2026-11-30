"""Experiment 0 script tests, using SYNTHETIC Pima-shaped data only."""
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest

import train_pima


def _synthetic_pima(n: int = 200, seed: int = 0) -> pd.DataFrame:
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
    df.loc[rng.choice(n, 20, replace=False), "Insulin"] = 0  # zero = "not measured"
    df["Outcome"] = (df["Glucose"] > 130).astype(int)
    return df[train_pima.COLUMNS]


@pytest.fixture
def headerless_csv(tmp_path: Path) -> Path:
    path = tmp_path / "pima.csv"
    _synthetic_pima().to_csv(path, header=False, index=False)
    return path


def test_load_headerless_assigns_expected_columns(headerless_csv: Path):
    df = train_pima.load_pima(headerless_csv)
    assert list(df.columns) == train_pima.COLUMNS
    assert len(df) == 200


def test_load_headered_file_requires_header_present(tmp_path: Path):
    path = tmp_path / "with_header.csv"
    _synthetic_pima().to_csv(path, index=False)
    with pytest.raises(train_pima.SchemaError, match="--header present"):
        train_pima.load_pima(path, "none")
    assert list(train_pima.load_pima(path, "present").columns) == train_pima.COLUMNS


def test_load_rejects_wrong_column_count(tmp_path: Path):
    path = tmp_path / "bad.csv"
    _synthetic_pima().iloc[:, :7].to_csv(path, header=False, index=False)
    with pytest.raises(train_pima.SchemaError, match="Expected 9 columns"):
        train_pima.load_pima(path)


def test_load_rejects_reordered_header(tmp_path: Path):
    path = tmp_path / "reordered.csv"
    df = _synthetic_pima()
    df[list(reversed(train_pima.COLUMNS))].to_csv(path, index=False)
    with pytest.raises(train_pima.SchemaError, match="Header must be exactly"):
        train_pima.load_pima(path, "present")


def test_load_rejects_non_binary_outcome(tmp_path: Path):
    path = tmp_path / "labels.csv"
    df = _synthetic_pima()
    df.loc[0, "Outcome"] = 2
    df.to_csv(path, header=False, index=False)
    with pytest.raises(train_pima.SchemaError, match="Outcome"):
        train_pima.load_pima(path)


def test_main_trains_and_saves_loadable_model(headerless_csv: Path, tmp_path: Path, capsys):
    out = tmp_path / "models" / "model.joblib"
    assert train_pima.main(["--data", str(headerless_csv), "--out", str(out)]) == 0
    model = joblib.load(out)  # created by this test: trusted
    assert list(model.named_steps) == ["preprocessing", "classifier"]
    assert list(model.classes_) == [0, 1]
    assert "sha256" in capsys.readouterr().out


def test_main_missing_file_returns_error_without_traceback(tmp_path: Path, capsys):
    assert train_pima.main(["--data", str(tmp_path / "absent.csv"), "--out", str(tmp_path / "m.joblib")]) == 2
    assert "not found" in capsys.readouterr().err


def test_split_settings_are_the_historical_ones():
    assert (train_pima.TEST_SIZE, train_pima.RANDOM_STATE) == (0.2, 42)


def test_train_is_deterministic(headerless_csv: Path):
    df = train_pima.load_pima(headerless_csv)
    (m1, r1), (m2, r2) = train_pima.train(df), train_pima.train(df)
    assert r1["confusion_matrix"] == r2["confusion_matrix"]
    np.testing.assert_array_equal(m1.named_steps["classifier"].coef_, m2.named_steps["classifier"].coef_)
