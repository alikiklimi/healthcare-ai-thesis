"""W1 descriptive statistics on synthetic data only (no real dataset)."""
import json

import numpy as np
import pandas as pd
import pytest

from diabetes_ml import descriptive
from diabetes_ml.benchmark import CVConfig, run_dataset as run_cv
from diabetes_ml.datasets import load_dataset
from diabetes_ml.descriptive import (
    MIN_CELL, bmi_band, cross_table, decade_band, describe, proportion_table, run_dataset, wilson,
)
from diabetes_ml.final_eval import FinalEvalError
from diabetes_ml.splits import dev_test_split, make_groups

FAST = CVConfig(outer_splits=3, outer_repeats=1, inner_splits=2)


def test_wilson_matches_known_values():
    lo, hi = wilson(10, 100)  # textbook value: 0.0552 to 0.1744
    assert lo == pytest.approx(0.0552, abs=1e-4) and hi == pytest.approx(0.1744, abs=1e-4)
    assert wilson(0, 20)[0] == 0.0 and wilson(20, 20)[1] == 1.0
    with pytest.raises(ValueError):
        wilson(0, 0)


def test_bands_follow_bmi5cat_edges_and_keep_missing():
    bands = bmi_band(pd.Series([18.4, 18.5, 24.9, 25.0, 29.9, 30.0, np.nan]))
    assert bands.tolist()[:6] == ["<18.5", "18.5-<25", "18.5-<25", "25-<30", "25-<30", ">=30"]
    assert pd.isna(bands.iloc[6])
    assert decade_band(pd.Series([21, 30, 59, 60])).tolist() == ["<30", "30-39", "50-59", "60+"]


def test_small_cells_are_suppressed_and_counts_add_up():
    y = pd.Series([1] * 5 + [0] * 25 + [1] * 3)
    band = pd.Series(["a"] * 30 + ["b"] * 3)
    a, b, c = proportion_table(y, band, ["a", "b", "c"])
    assert a["n"] == 30 and a["positives"] == 5 and a["lo"] < 5 / 30 < a["hi"]
    assert b["suppressed"] and b["positives"] is None and b["n"] == f"<{MIN_CELL}"
    assert c["n"] == 0 and c["proportion"] is None
    cross = cross_table(y, band, ["a"], pd.Series(["x"] * 33), ["x"])
    assert cross[0]["group"] == "a" and cross[0]["n"] == 30


def test_cdc_age_codes_map_to_brfss_bands():
    rng = np.random.default_rng(0)
    X = pd.DataFrame({"Age": rng.integers(1, 14, 2000).astype(float), "BMI": rng.integers(15, 45, 2000).astype(float)})
    y = pd.Series(rng.integers(0, 2, 2000))
    t = describe("cdc_binary", X, y)
    assert [r["band"] for r in t["by_age"]] == ["18-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50-54",
                                               "55-59", "60-64", "65-69", "70-74", "75-79", "80+"]
    assert sum(r["n"] for r in t["by_age"]) == 2000 and len(t["by_age_and_bmi"]) == 13 * 4


@pytest.fixture
def frozen(pima_root, tmp_path):
    root, spec = pima_root
    out = tmp_path / "results"
    run_cv(spec.id, data_root=root, out_dir=out, models=("dummy",), seed=11, n_jobs=1, spec=spec, cfg=FAST)
    return root, spec, out


def test_only_development_rows_are_described(frozen, monkeypatch):
    root, spec, out = frozen
    X, y, _ = load_dataset(spec, root)
    dev_idx, test_idx = dev_test_split(y, make_groups(X, True), seed=11)
    seen = {}
    real = descriptive.describe
    monkeypatch.setattr(descriptive, "describe", lambda sid, Xd, yd: seen.update(X=Xd) or real(sid, Xd, yd))
    path = run_dataset(spec.id, data_root=root, out_dir=out, seed=11, spec=spec)
    rec = json.loads(path.read_text())
    assert rec["dataset"]["rows_described"] == len(dev_idx)
    assert set(seen["X"].index) == set(dev_idx) and not set(seen["X"].index) & set(test_idx)
    assert rec["tables"]["overall"]["n"] == len(dev_idx)
    assert "min" not in json.dumps(rec["tables"]["age_by_outcome"])  # no extreme values reported
    assert path.with_suffix(".md").read_text().startswith("# Descriptive statistics")


def test_refuses_without_frozen_split(pima_root, tmp_path):
    root, spec = pima_root
    with pytest.raises(FinalEvalError, match="never creates a split"):
        run_dataset(spec.id, data_root=root, out_dir=tmp_path / "empty", seed=11, spec=spec)


def test_pima_zero_bmi_is_missing(frozen):
    root, spec, out = frozen
    rec = json.loads(run_dataset(spec.id, data_root=root, out_dir=out, seed=11, spec=spec).read_text())
    t = rec["tables"]
    counted = sum(r["n"] for r in t["by_bmi"] if isinstance(r["n"], int))
    suppressed = [r for r in t["by_bmi"] if r.get("suppressed")]
    assert counted + t["bmi_missing"] <= rec["dataset"]["rows_described"]
    assert suppressed or counted + t["bmi_missing"] == rec["dataset"]["rows_described"]
