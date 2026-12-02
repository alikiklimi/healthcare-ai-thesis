"""WHO weekly COVID-19 cases/deaths: checksum-verified loading and series checks.

Source (decision #35): WHO COVID-19 dashboard, "Weekly COVID-19 cases and deaths
by date reported to WHO", https://srhdpeuwpubsa.blob.core.windows.net/whdh/COVID/WHO-COVID-19-global-data.csv
(downloaded 2026-12-02T22:22Z). CC BY 4.0 with WHO's additional terms. Required
citation: "World Health Organization 2023 data.who.int, WHO Coronavirus (COVID-19)
dashboard > More resources [Dashboard]." WHO revises past weeks retrospectively,
so results hold for this file version only (pinned by SHA-256).
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

WHO_FILE = "who_covid/WHO-COVID-19-global-data.csv"
WHO_SHA256 = "fcea1e8b168c99b69aa611ca46e486c51f04a88e27e92c1d7b07f033ab9951ce"
COLUMNS = ["Date_reported", "Country_code", "Country", "WHO_region", "New_cases",
           "Cumulative_cases", "New_deaths", "Cumulative_deaths"]


class DataError(ValueError):
    pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_who(data_root: Path, expected_sha256: str | None = WHO_SHA256) -> tuple[pd.DataFrame, str]:
    """Load the WHO weekly file. Empty cells stay missing (NaN), never 0."""
    path = Path(data_root) / WHO_FILE
    if not path.is_file():
        raise FileNotFoundError(f"WHO file not found at {path}; see docs/claude/DATASET_REGISTRY.md (who_covid).")
    sha = sha256_file(path)
    if expected_sha256 and sha != expected_sha256:
        raise DataError(f"WHO file SHA-256 {sha} does not match the registry ({expected_sha256}).")
    # "NA" is Namibia's country code, so only empty cells count as missing.
    df = pd.read_csv(path, keep_default_na=False, na_values=[""])
    if list(df.columns) != COLUMNS:
        raise DataError(f"Unexpected columns {list(df.columns)}")
    df["Date_reported"] = pd.to_datetime(df["Date_reported"], format="%Y-%m-%d")
    for col in ("New_cases", "New_deaths"):
        # The file holds a few negative weekly values (retrospective corrections, 18 rows of
        # New_cases in the pinned version, none for GR/IT/PT/BG). They are checked per series.
        df[col] = pd.to_numeric(df[col], errors="raise").astype(float)
    return df, sha


def weekly_series(df: pd.DataFrame, country_code: str, start: str, end: str,
                  column: str = "New_cases", allow_missing: bool = False) -> tuple[pd.Series, dict]:
    """Weekly series for one country and window, with quality checks.

    Missing weeks *before the country's first reported value* are set to 0 (nothing
    reported yet). A missing week after that, inside the window, is an error and is
    never silently filled; with ``allow_missing`` (description only) it stays NaN and
    is counted in ``missing_weeks``.
    """
    rows = df[df["Country_code"] == country_code].sort_values("Date_reported")
    if rows.empty:
        raise DataError(f"No rows for country {country_code}")
    if rows["Date_reported"].duplicated().any():
        raise DataError(f"{country_code}: duplicate dates")
    if not (rows["Date_reported"].dt.day_of_week == 6).all():
        raise DataError(f"{country_code}: dates are not all Sundays")
    full = rows.set_index("Date_reported")[column]
    grid = pd.date_range(full.index.min(), full.index.max(), freq="W-SUN")
    full = full.reindex(grid)
    first = full.first_valid_index()
    leading = full.index < first
    filled = pd.Series(leading & full.isna().to_numpy(), index=full.index)
    full[leading] = full[leading].fillna(0.0)

    window = full.loc[pd.Timestamp(start):pd.Timestamp(end)]
    expected = pd.date_range(pd.Timestamp(start), pd.Timestamp(end), freq="W-SUN")
    if len(window) != len(expected):
        raise DataError(f"{country_code}: window {start}..{end} not fully covered by the file")
    missing = window[window.isna()]
    if len(missing) and not allow_missing:
        raise DataError(f"{country_code} {column}: {len(missing)} missing week(s) inside the window, "
                        f"first {missing.index[0].date()}; refusing to fill them")
    negative = window[window < 0]
    if len(negative):
        raise DataError(f"{country_code} {column}: {len(negative)} negative week(s) (corrections) inside the window, "
                        f"first {negative.index[0].date()}; refusing to use them")
    quality = {"country": str(rows["Country"].iloc[0]), "weeks": int(len(window)),
               "leading_missing_set_to_zero": int(filled.loc[window.index].sum()),
               "zero_weeks": int((window == 0).sum()), "missing_weeks": int(len(missing))}
    return window.astype(float), quality


def to_log(y) -> np.ndarray:
    """log(1 + count): the scale forecasts are made and evaluated on."""
    return np.log1p(np.asarray(y, dtype=float))
