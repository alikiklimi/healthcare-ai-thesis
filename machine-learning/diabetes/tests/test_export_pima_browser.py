"""Browser-export tests, using SYNTHETIC Pima-shaped data only.

Re-implements the frontend formula (frontend/src/lib/pimaModel.ts) in Python and
checks it reproduces the fitted pipeline's scores and classes.
"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest

import export_pima_browser
import train_pima
from test_train_pima import _synthetic_pima


def _browser_score(params: dict, row: dict) -> tuple[float, int]:
    z = params["intercept"]
    for f in params["features"]:
        x = row[f["name"]]
        if f["zero_is_missing"] and x == 0:
            x = f["median"]
        z += f["coef"] * (x - f["mean"]) / f["scale"]
    return 1 / (1 + np.exp(-z)), int(z > 0)


@pytest.fixture(scope="module")
def fitted():
    df = _synthetic_pima(n=300, seed=1)
    model, _ = train_pima.train(df)
    return model, df


def test_export_matches_pipeline_on_every_row(fitted):
    model, df = fitted
    params = export_pima_browser.export_params(model)
    assert [f["name"] for f in params["features"]] == export_pima_browser.FEATURES

    raw = df[export_pima_browser.FEATURES]
    X = raw.copy()
    X[train_pima.MISSING_ZERO_COLS] = X[train_pima.MISSING_ZERO_COLS].replace(0, np.nan)
    expected_scores = model.predict_proba(X)[:, 1]
    expected_classes = model.predict(X)

    for row, score, cls in zip(raw.to_dict("records"), expected_scores, expected_classes):
        got_score, got_cls = _browser_score(params, row)
        assert got_score == pytest.approx(score, abs=1e-12)
        assert got_cls == cls


def test_only_zero_missing_columns_have_medians(fitted):
    params = export_pima_browser.export_params(fitted[0])
    for f in params["features"]:
        assert (f["median"] is not None) == f["zero_is_missing"]
        assert f["zero_is_missing"] == (f["name"] in train_pima.MISSING_ZERO_COLS)


def test_cli_writes_json_and_parity_file(fitted, tmp_path: Path):
    model, df = fitted
    model_path = tmp_path / "model.joblib"
    joblib.dump(model, model_path)
    csv = tmp_path / "pima.csv"
    df.to_csv(csv, header=False, index=False)
    out, parity = tmp_path / "params.json", tmp_path / "parity.json"

    assert export_pima_browser.main([
        "--model", str(model_path), "--out", str(out),
        "--parity-data", str(csv), "--parity-out", str(parity),
    ]) == 0
    params = json.loads(out.read_text())
    rows = json.loads(parity.read_text())
    assert len(rows) == len(df)
    for r in rows[:25]:
        assert _browser_score(params, r["input"])[0] == pytest.approx(r["score"], abs=1e-12)


def test_cli_reports_missing_model(tmp_path: Path):
    assert export_pima_browser.main(["--model", str(tmp_path / "nope.joblib"), "--out", str(tmp_path / "x.json")]) == 2
