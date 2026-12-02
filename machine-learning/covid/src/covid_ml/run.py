"""W2/W3 runner: descriptive analytics + rolling-origin forecasting on WHO weekly cases.

Pre-declared analysis plan (decisions #33, #34; fixed before any forecast was produced):

* PRIMARY: Greece (GR), 2020-03-01 to 2023-08-27, the period before WHO moved
  member-state reporting to weekly (August 2023). Comparison countries in the same
  window: Italy (IT), Portugal (PT) and North Macedonia (MK).
  Bulgaria (BG) was planned but has a missing week of cases inside the window
  (2022-08-28), which the loader refuses to fill. It was replaced by the first
  country with complete weekly cases in a fixed order (Greece's neighbours AL, MK,
  TR, CY), using data completeness only, before any forecast result was seen.
  Countries must have complete cases; deaths are only described, and their
  missing weeks are counted, not filled.
* SENSITIVITY: Greece, 2020-03-01 to 2025-12-28 (includes the low-testing period).
* Target: weekly reported new cases, log(1 + x). Deaths are described, not forecast.
* Models, horizons, origins, metrics and intervals: see ``forecast.py``.
* A model that does not beat ``naive`` is reported as such (decision #34).

Reported counts reflect testing and reporting policy, not infections. This is a
methods exercise, not an epidemiological model or a public-health tool.

Usage (from machine-learning/covid):
    PYTHONPATH=src python -m covid_ml.run
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn

from covid_ml import __version__
from covid_ml.data import WHO_FILE, load_who, to_log, weekly_series
from covid_ml.forecast import (
    BLOCK, BOOT_SEED, HORIZONS, MIN_TRAIN, MODELS, N_BOOT, rolling_origin, summarise,
)

PKG_ROOT = Path(__file__).resolve().parents[2]  # machine-learning/covid
REPO_ROOT = PKG_ROOT.parents[1]
DEFAULT_DATA_ROOT = REPO_ROOT / "data" / "raw"
DEFAULT_OUT = PKG_ROOT / "results" / "who_weekly"

ANALYSES = {
    "primary": {"window": ("2020-03-01", "2023-08-27"), "countries": ("GR", "IT", "PT", "MK")},
    "sensitivity_gr_to_2025": {"window": ("2020-03-01", "2025-12-28"), "countries": ("GR",)},
}
STATUS = ("W2/W3 (decisions #33, #34). WHO weekly REPORTED cases; forecasts of a reporting series, "
          "not infections; not a public-health tool. Research prototype.")
CITATION = ("World Health Organization 2023 data.who.int, WHO Coronavirus (COVID-19) dashboard > "
            "More resources [Dashboard]. https://data.who.int/dashboards/covid19/more-resources")


def git_state(root: Path = PKG_ROOT) -> dict:
    """Commit and dirty flag; untracked code under ``root/src`` counts as dirty."""
    def run(*args):
        try:
            return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return None
    tracked = run("status", "--porcelain", "--untracked-files=no")
    new_code = run("status", "--porcelain", "--untracked-files=all", "--", str(root / "src"))
    dirty = None if tracked is None or new_code is None else bool(tracked or new_code)
    return {"commit": run("rev-parse", "HEAD"), "dirty": dirty}


def describe(cases: pd.Series, deaths: pd.Series, quality: dict) -> dict:
    peak = cases.idxmax()
    by_year = cases.groupby(cases.index.year).sum()
    return quality | {
        "start": str(cases.index[0].date()), "end": str(cases.index[-1].date()),
        "total_cases": int(cases.sum()), "total_deaths_reported": int(deaths.sum()),
        "peak_week": str(peak.date()), "peak_cases": int(cases.max()),
        "median_weekly_cases": float(cases.median()),
        "cases_by_year": {int(k): int(v) for k, v in by_year.items()},
    }


def run_all(data_root: Path = DEFAULT_DATA_ROOT, out_dir: Path = DEFAULT_OUT, expected_sha256="registry",
            analyses=ANALYSES, log=print) -> Path:
    kwargs = {} if expected_sha256 == "registry" else {"expected_sha256": expected_sha256}
    df, sha = load_who(data_root, **kwargs)
    out_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "status": STATUS, "citation": CITATION,
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "git": git_state(),
        "environment": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
                        "scikit_learn": sklearn.__version__, "covid_ml": __version__},
        "data": {"file": WHO_FILE, "sha256": sha, "target": "log(1 + New_cases)"},
        "protocol": {"horizons": list(HORIZONS), "min_train_weeks": MIN_TRAIN, "models": list(MODELS),
                     "baseline": "naive", "block_bootstrap": {"block": BLOCK, "n_boot": N_BOOT, "seed": BOOT_SEED},
                     "analyses": {k: {"window": list(v["window"]), "countries": list(v["countries"])}
                                  for k, v in analyses.items()}},
        "analyses": {},
    }
    rows_out = []
    for name, spec in analyses.items():
        start, end = spec["window"]
        report["analyses"][name] = {}
        for cc in spec["countries"]:
            cases, q = weekly_series(df, cc, start, end, "New_cases")
            deaths, dq = weekly_series(df, cc, start, end, "New_deaths", allow_missing=True)
            log(f"[{name}] {cc}: {len(cases)} weeks, forecasting …")
            rows = rolling_origin(to_log(cases.to_numpy()))
            dates = cases.index
            for r in rows:
                rows_out.append({"analysis": name, "country": cc, "origin_date": str(dates[r["origin"]].date()),
                                 "target_date": str(dates[r["origin"] + r["h"]].date()),
                                 **{k: r[k] for k in ("h", "model", "forecast", "actual", "abs_err")}})
            desc = describe(cases, deaths, q) | {"deaths_missing_weeks": dq["missing_weeks"]}
            report["analyses"][name][cc] = {"descriptive": desc, "forecast": summarise(rows)}
    with gzip.open(out_dir / "forecasts.csv.gz", "wt", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows_out[0]))
        writer.writeheader()
        for r in rows_out:
            writer.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})
    path = out_dir / "who_weekly_report.json"
    path.write_text(json.dumps(report, indent=1) + "\n")
    path.with_suffix(".md").write_text(markdown_summary(report))
    log(f"wrote {path}")
    return path


def _ci(r):
    if r["diff_mae_log_vs_naive"] is None:
        return "baseline"
    if r["diff_mae_log_vs_naive"] == 0 and r["diff_lo"] == r["diff_hi"] == 0:
        return "identical to naive"
    if r["diff_lo"] is None or np.isnan(r["diff_lo"]):
        return f"{r['diff_mae_log_vs_naive']:+.3f} (CI n/a)"
    return f"{r['diff_mae_log_vs_naive']:+.3f} [{r['diff_lo']:+.3f}, {r['diff_hi']:+.3f}]"


def markdown_summary(report: dict) -> str:
    lines = ["# WHO weekly COVID-19 cases: descriptive analytics and forecasting feasibility", "",
             f"**Status:** {report['status']}", "", f"**Data:** {report['citation']}",
             f"File `{report['data']['file']}`, sha256 `{report['data']['sha256'][:12]}…`. "
             "WHO revises past weeks, so results hold for this file version.",
             f"- Code `{(report['git']['commit'] or 'unknown')[:10]}`{' (dirty)' if report['git']['dirty'] else ''}",
             f"- Rolling origin, step 1 week, ≥ {report['protocol']['min_train_weeks']} training weeks, horizons "
             f"{report['protocol']['horizons']}; errors on log(1 + cases). Difference vs naive = mean absolute "
             "error difference (negative = better than naive), 95% moving-block bootstrap interval.", ""]
    for name, countries in report["analyses"].items():
        lines += [f"## Analysis `{name}`", "",
                  "| Country | Weeks | Total cases | Reported deaths | Peak week (cases) | Zero weeks |",
                  "|---|---|---|---|---|---|"]
        for cc, res in countries.items():
            d = res["descriptive"]
            gap = f" ({d['deaths_missing_weeks']} weeks missing)" if d["deaths_missing_weeks"] else ""
            lines.append(f"| {d['country']} ({cc}) | {d['weeks']} | {d['total_cases']:,} | "
                         f"{d['total_deaths_reported']:,}{gap} | {d['peak_week']} ({d['peak_cases']:,}) | "
                         f"{d['zero_weeks']} |")
        for cc, res in countries.items():
            lines += ["", f"### {cc}: forecast errors", "",
                      "| h | Model | Origins | MAE (log) | MASE | MAE (cases) | Δ MAE vs naive [95% CI] | Better than naive |",
                      "|---|---|---|---|---|---|---|---|"]
            for r in res["forecast"]:
                share = ("—" if r["share_better_than_naive"] is None or _ci(r) == "identical to naive"
                         else f"{100 * r['share_better_than_naive']:.0f}%")
                mase = "n/a" if r["mase"] is None else f"{r['mase']:.2f}"
                lines.append(f"| {r['h']} | {r['model']} | {r['n_origins']} | {r['mae_log']:.3f} | {mase} | "
                             f"{r['mae_count']:,.0f} | {_ci(r)} | {share} |")
        lines.append("")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WHO weekly COVID-19 analytics and forecasting (W2/W3)")
    parser.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    try:
        run_all(args.data_root, args.out)
    except (FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
