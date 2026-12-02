"""W1 (decision #32): descriptive age/BMI statistics on DEVELOPMENT rows only.

"Disease-related percentages by age" from the proposal, implemented as
descriptive sample statistics. Rules:

* Development rows only: the frozen test rows (seed 20261130) are excluded,
  even for description. The split is verified, never created.
* Proportions are **unweighted sample proportions** with 95% Wilson intervals.
  The CDC file has no BRFSS survey weights, so these are not population
  prevalence estimates. They describe groups, never an individual's risk.
* Anonymity: only aggregate counts are produced. Cells with fewer than
  ``MIN_CELL`` rows are suppressed. No minimum/maximum values are reported.
* Rows are counted as they appear in each file. Early Stage contains exact
  duplicate rows, which may or may not be the same person, so its intervals
  are optimistic.

CDC coding (verified 2026-12-03 in CDC, "Calculated Variables in the 2015 Data
File of the BRFSS", Section 7): ``Age`` = ``_AGEG5YR`` codes 1-13 (18-24, then
5-year bands to 80+). BMI bands follow ``_BMI5CAT`` (<18.5, 18.5-<25, 25-<30,
>=30). The Kaggle file stores BMI as whole numbers, so band edges are approximate.

Usage (from machine-learning/diabetes):
    PYTHONPATH=src python -m diabetes_ml.descriptive --dataset all
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from diabetes_ml.benchmark import DEFAULT_DATA_ROOT, DEFAULT_RESULTS, SPLIT_SEED
from diabetes_ml.datasets import SPECS, DatasetSpec, load_dataset
from diabetes_ml.final_eval import FinalEvalError, git_state, verify_split
from diabetes_ml.splits import dev_test_split, make_groups

MIN_CELL = 10
Z95 = 1.959963984540054
STATUS = ("DESCRIPTIVE (W1, decision #32). Unweighted sample proportions on development rows; "
          "not population prevalence, not individual risk. Research prototype.")

CDC_AGE_BANDS = {1: "18-24", 2: "25-29", 3: "30-34", 4: "35-39", 5: "40-44", 6: "45-49", 7: "50-54",
                 8: "55-59", 9: "60-64", 10: "65-69", 11: "70-74", 12: "75-79", 13: "80+"}
BMI_BANDS = ("<18.5", "18.5-<25", "25-<30", ">=30")
DECADE_BANDS = ("<30", "30-39", "40-49", "50-59", "60+")
SAMPLE_NOTES = {
    "cdc_binary": "BRFSS 2015 telephone survey, self-reported diagnosis; prediabetes is coded 0 in this file. "
                  "Without survey weights the shares describe this sample, not the US population.",
    "pima": "A specific, selected population (see DATASET_REGISTRY.md); small sample, so intervals are wide.",
    "early_stage": "A collected clinical questionnaire sample (see DATASET_REGISTRY.md). The outcome share reflects "
                   "how the sample was assembled, not prevalence. Exact duplicate rows are counted as rows.",
}


def wilson(k: int, n: int, z: float = Z95) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion."""
    if n <= 0:
        raise ValueError("n must be positive")
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return float(max(0.0, centre - half)), float(min(1.0, centre + half))


def bmi_band(bmi: pd.Series) -> pd.Series:
    """_BMI5CAT bands; NaN stays NaN (missing)."""
    out = pd.cut(bmi, bins=[-np.inf, 18.5, 25.0, 30.0, np.inf], labels=BMI_BANDS, right=False)
    return out.astype(object).where(bmi.notna())


def decade_band(age: pd.Series) -> pd.Series:
    out = pd.cut(age, bins=[-np.inf, 30, 40, 50, 60, np.inf], labels=DECADE_BANDS, right=False)
    return out.astype(object)


def proportion_table(y: pd.Series, band: pd.Series, order) -> list[dict]:
    """Outcome proportion per band, with Wilson CI and small-cell suppression."""
    rows = []
    for name in order:
        mask = (band == name).to_numpy()
        n = int(mask.sum())
        if n == 0:
            rows.append({"band": name, "n": 0, "positives": None, "proportion": None, "lo": None, "hi": None})
            continue
        if n < MIN_CELL:
            rows.append({"band": name, "n": f"<{MIN_CELL}", "positives": None, "proportion": None,
                         "lo": None, "hi": None, "suppressed": True})
            continue
        k = int(y.to_numpy()[mask].sum())
        lo, hi = wilson(k, n)
        rows.append({"band": name, "n": n, "positives": k, "proportion": k / n, "lo": lo, "hi": hi})
    return rows


def cross_table(y: pd.Series, a: pd.Series, a_order, b: pd.Series, b_order) -> list[dict]:
    rows = []
    for name in a_order:
        sub = (a == name).to_numpy()
        for row in proportion_table(y[sub], b[sub], b_order):
            rows.append({"group": name} | row)
    return rows


def numeric_summary(x: pd.Series, y: pd.Series) -> dict:
    """Mean, SD, median and IQR by outcome (no min/max, for anonymity)."""
    out = {}
    for label, name in ((0, "negative"), (1, "positive")):
        v = x[(y == label).to_numpy()].dropna()
        if len(v) < MIN_CELL:
            out[name] = {"n": f"<{MIN_CELL}", "suppressed": True}
            continue
        q1, med, q3 = np.percentile(v, [25, 50, 75])
        out[name] = {"n": int(len(v)), "mean": float(v.mean()), "sd": float(v.std(ddof=1)),
                     "median": float(med), "q1": float(q1), "q3": float(q3)}
    return out


def describe(spec_id: str, X: pd.DataFrame, y: pd.Series) -> dict:
    """Dataset-specific tables. ``X``/``y`` must already be development rows."""
    y = y.reset_index(drop=True)
    X = X.reset_index(drop=True)
    out = {"overall": proportion_table(y, pd.Series(["all"] * len(y)), ["all"])[0]}
    if spec_id == "cdc_binary":
        age = X["Age"].map(CDC_AGE_BANDS)
        bmi = bmi_band(X["BMI"])
        out["by_age"] = proportion_table(y, age, CDC_AGE_BANDS.values())
        out["by_bmi"] = proportion_table(y, bmi, BMI_BANDS)
        out["by_age_and_bmi"] = cross_table(y, age, CDC_AGE_BANDS.values(), bmi, BMI_BANDS)
    elif spec_id == "pima":
        bmi = X["BMI"].where(X["BMI"] > 0)  # 0 = missing in Pima (same rule as the pipeline)
        out["by_age"] = proportion_table(y, decade_band(X["Age"]), DECADE_BANDS)
        out["by_bmi"] = proportion_table(y, bmi_band(bmi), BMI_BANDS)
        out["bmi_missing"] = int(bmi.isna().sum())
        out["age_by_outcome"] = numeric_summary(X["Age"], y)
        out["bmi_by_outcome"] = numeric_summary(bmi, y)
    elif spec_id == "early_stage":
        obesity = X["Obesity"].map({0.0: "no", 1.0: "yes"})
        out["by_age"] = proportion_table(y, decade_band(X["Age"]), DECADE_BANDS)
        out["by_obesity_symptom"] = proportion_table(y, obesity, ("no", "yes"))
        out["age_by_outcome"] = numeric_summary(X["Age"], y)
    else:
        raise ValueError(f"No descriptive plan for {spec_id}")
    return out


def run_dataset(dataset_id: str, data_root: Path = DEFAULT_DATA_ROOT, out_dir: Path = DEFAULT_RESULTS,
                seed: int = SPLIT_SEED, spec: DatasetSpec | None = None) -> Path:
    spec = spec or SPECS[dataset_id]
    X, y, file_sha = load_dataset(spec, data_root)
    groups = make_groups(X, spec.group_duplicates)
    dev_idx, test_idx = dev_test_split(y, groups, seed)
    split_info = verify_split(out_dir, spec, seed, test_idx, file_sha)
    X_dev, y_dev = X.iloc[dev_idx], y.iloc[dev_idx]
    del X, y  # test rows are never described

    report = {
        "status": STATUS,
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "git": git_state(),
        "dataset": {"id": spec.id, "file": spec.relative_path, "sha256": file_sha, "target": spec.target,
                    "positive_label": "1", "rows_described": int(len(y_dev)), "rows": "development only"},
        "split": split_info,
        "method": {"proportion": "unweighted sample proportion", "interval": "95% Wilson score",
                   "min_cell": MIN_CELL, "bmi_bands": list(BMI_BANDS),
                   "age_bands": list(CDC_AGE_BANDS.values()) if spec.id == "cdc_binary" else list(DECADE_BANDS)},
        "tables": describe(spec.id, X_dev, y_dev),
    }
    path = out_dir / spec.id / f"descriptive_dev_seed{seed}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=1) + "\n")
    path.with_suffix(".md").write_text(markdown_summary(report))
    return path


def _row(r: dict, first: str) -> str:
    if r.get("suppressed"):
        return f"| {first} | {r['n']} | suppressed | — |"
    if r["proportion"] is None:
        return f"| {first} | 0 | — | — |"
    return f"| {first} | {r['n']:,} | {r['positives']:,} | {100 * r['proportion']:.1f}% [{100 * r['lo']:.1f}, {100 * r['hi']:.1f}] |"


def markdown_summary(report: dict) -> str:
    d, t = report["dataset"], report["tables"]
    lines = [f"# Descriptive statistics: `{d['id']}` (development rows)", "", f"**Status:** {report['status']}", "",
             f"- Rows described: {d['rows_described']:,} (development only; split `{report['split']['split_file']}` verified)",
             f"- Outcome: `{d['target']}` = 1. Proportions are unweighted, with 95% Wilson intervals; "
             f"bands with fewer than {report['method']['min_cell']} rows are suppressed",
             f"- Code `{(report['git']['commit'] or 'unknown')[:10]}`{' (dirty)' if report['git']['dirty'] else ''}",
             f"- Sample: {SAMPLE_NOTES[d['id']]}",
             ""]
    header = ["| {} | Rows | Outcome = 1 | Proportion [95% CI] |", "|---|---|---|---|"]
    lines += ["## Overall", "", header[0].format("Group"), header[1], _row(t["overall"], "all")]
    titles = {"by_age": "By age band", "by_bmi": "By BMI band", "by_obesity_symptom": "By reported obesity (yes/no)"}
    for key, title in titles.items():
        if key in t:
            lines += ["", f"## {title}", "", header[0].format("Band"), header[1]]
            lines += [_row(r, r["band"]) for r in t[key]]
    if "by_age_and_bmi" in t:
        lines += ["", "## By age band and BMI band", "", "| Age | BMI | Rows | Outcome = 1 | Proportion [95% CI] |",
                  "|---|---|---|---|---|"]
        lines += [_row(r, f"{r['group']} | {r['band']}") for r in t["by_age_and_bmi"]]
    for key, title in (("age_by_outcome", "Age"), ("bmi_by_outcome", "BMI")):
        if key in t:
            lines += ["", f"## {title} by outcome", "", "| Outcome | Rows | Mean (SD) | Median [IQR] |", "|---|---|---|---|"]
            for name, s in t[key].items():
                if s.get("suppressed"):
                    lines.append(f"| {name} | {s['n']} | suppressed | — |")
                else:
                    lines.append(f"| {name} | {s['n']:,} | {s['mean']:.1f} ({s['sd']:.1f}) | "
                                 f"{s['median']:.1f} [{s['q1']:.1f}, {s['q3']:.1f}] |")
    if "bmi_missing" in t:
        lines += ["", f"BMI recorded as 0 (missing) in {t['bmi_missing']} development rows; excluded from BMI tables."]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="W1 descriptive age/BMI statistics (development rows only)")
    parser.add_argument("--dataset", required=True, choices=[*SPECS, "all"])
    parser.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    parser.add_argument("--out", type=Path, default=DEFAULT_RESULTS)
    args = parser.parse_args(argv)
    for dataset_id in (list(SPECS) if args.dataset == "all" else [args.dataset]):
        try:
            print(f"wrote {run_dataset(dataset_id, args.data_root, args.out)}")
        except (FinalEvalError, FileNotFoundError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
