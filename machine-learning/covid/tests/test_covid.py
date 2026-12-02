"""WP9 COVID analytics/forecasting on synthetic data only (no real WHO file)."""
import gzip
import json

import numpy as np
import pandas as pd
import pytest

from covid_ml import forecast as fc
from covid_ml.data import COLUMNS, WHO_FILE, DataError, load_who, weekly_series
from covid_ml.run import run_all


def _who_frame(weeks=160, codes=("GR", "NA"), seed=0):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2020-01-05", periods=weeks, freq="W-SUN")
    rows = []
    for cc in codes:
        cases = np.round(1000 * (1.5 + np.sin(np.arange(weeks) / 8)) + rng.integers(0, 100, weeks))
        for i, d in enumerate(dates):
            rows.append([d.strftime("%Y-%m-%d"), cc, f"Country {cc}", "EURO",
                         "" if i < 3 else int(cases[i]), 0, "" if i < 3 else int(cases[i] // 100), 0])
    return pd.DataFrame(rows, columns=COLUMNS)


@pytest.fixture
def who_root(tmp_path):
    path = tmp_path / WHO_FILE
    path.parent.mkdir(parents=True)
    _who_frame().to_csv(path, index=False)
    return tmp_path


def test_loader_checks_checksum_and_keeps_namibia_code(who_root):
    with pytest.raises(DataError, match="SHA-256"):
        load_who(who_root)  # synthetic file != registered checksum
    df, sha = load_who(who_root, expected_sha256=None)
    assert len(sha) == 64 and "NA" in set(df["Country_code"])  # "NA" is not a missing value
    assert df["New_cases"].isna().sum() == 6  # empty cells stay missing


def test_leading_missing_is_zero_but_inner_gap_is_refused(who_root):
    df, _ = load_who(who_root, expected_sha256=None)
    s, q = weekly_series(df, "GR", "2020-01-05", "2022-06-26")
    assert s.iloc[:3].tolist() == [0.0, 0.0, 0.0] and q["leading_missing_set_to_zero"] == 3
    gap = df.copy()
    gap.loc[(gap["Country_code"] == "GR") & (gap["Date_reported"] == "2021-01-03"), "New_cases"] = np.nan
    with pytest.raises(DataError, match="missing week"):
        weekly_series(gap, "GR", "2020-01-05", "2022-06-26")
    described, dq = weekly_series(gap, "GR", "2020-01-05", "2022-06-26", allow_missing=True)  # description only
    assert dq["missing_weeks"] == 1 and described.isna().sum() == 1  # counted, never filled
    with pytest.raises(DataError, match="not fully covered"):
        weekly_series(df, "GR", "2020-01-05", "2030-01-06")
    neg = df.copy()
    neg.loc[(neg["Country_code"] == "GR") & (neg["Date_reported"] == "2021-01-03"), "New_cases"] = -5
    with pytest.raises(DataError, match="negative"):
        weekly_series(neg, "GR", "2020-01-05", "2022-06-26")
    weekly_series(neg, "NA", "2020-01-05", "2022-06-26")  # another country's correction does not block


def test_non_sunday_dates_are_refused(who_root):
    df, _ = load_who(who_root, expected_sha256=None)
    df.loc[df.index[10], "Date_reported"] = pd.Timestamp("2020-03-11")
    with pytest.raises(DataError, match="Sundays"):
        weekly_series(df, "GR", "2020-01-05", "2022-06-26")


def test_baseline_models_on_known_series():
    y = np.arange(60, dtype=float)
    assert fc.naive(y, 2).tolist() == [59, 59]
    assert fc.drift(y, 3) == pytest.approx([60, 61, 62])
    assert fc.snaive(y, 2) == pytest.approx([8, 9])  # values 52 weeks before t+1, t+2
    assert fc.ses(np.full(60, 3.0), 2) == pytest.approx([3, 3])
    assert fc.lag_ridge(y, 2) == pytest.approx([60, 61], abs=0.05)
    h = fc.holt_damped(y, 4)
    assert 59 < h[0] < h[3] < 63  # follows the trend, damped


def test_no_model_sees_data_after_the_origin():
    rng = np.random.default_rng(1)
    y = np.cumsum(rng.normal(0, 0.2, 80)) + 5
    a = [r for r in fc.rolling_origin(y) if r["origin"] == 60]
    y2 = y.copy()
    y2[61:] += 10  # change only the future
    b = [r for r in fc.rolling_origin(y2) if r["origin"] == 60]
    assert [r["forecast"] for r in a] == [r["forecast"] for r in b]
    assert len({r["origin"] for r in fc.rolling_origin(y)}) == 80 - fc.MIN_TRAIN


def test_summary_and_block_bootstrap():
    rng = np.random.default_rng(2)
    y = np.cumsum(rng.normal(0, 0.2, 90)) + 5
    summary = fc.summarise(fc.rolling_origin(y))
    naive = [r for r in summary if r["model"] == "naive"]
    assert all(r["diff_mae_log_vs_naive"] is None for r in naive) and len(naive) == 4
    other = next(r for r in summary if r["model"] == "drift" and r["h"] == 1)
    assert other["diff_lo"] <= other["diff_mae_log_vs_naive"] <= other["diff_hi"]
    lo, hi = fc.block_bootstrap_mean_ci(np.ones(40))
    assert lo == hi == 1.0
    assert np.isnan(fc.block_bootstrap_mean_ci(np.ones(5))[0])


def test_run_all_writes_report_and_forecasts(who_root, tmp_path):
    analyses = {"primary": {"window": ("2020-01-05", "2022-06-26"), "countries": ("GR", "NA")}}
    path = run_all(who_root, tmp_path / "out", expected_sha256=None, analyses=analyses, log=lambda s: None)
    rep = json.loads(path.read_text())
    gr = rep["analyses"]["primary"]["GR"]
    assert gr["descriptive"]["weeks"] == 130 and gr["descriptive"]["leading_missing_set_to_zero"] == 3
    assert {r["model"] for r in gr["forecast"]} == set(fc.MODELS)
    assert rep["citation"].startswith("World Health Organization")
    with gzip.open(path.parent / "forecasts.csv.gz", "rt") as handle:
        header = handle.readline().strip().split(",")
    assert header[:4] == ["analysis", "country", "origin_date", "target_date"]
    assert path.with_suffix(".md").read_text().startswith("# WHO weekly")
