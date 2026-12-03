"""W7 (decision #38): aggregate data for the app's analytics page, from committed records only.

Reads, and never recomputes:
* ``machine-learning/covid/results/who_weekly/who_weekly_report.json`` and
  ``forecasts.csv.gz`` (W2/W3). The weekly series is the forecast record's
  ``actual`` column, from the first evaluated week onwards. It was stored as
  log(1 + cases) to 6 significant digits, so the counts shown are rounded to 3
  significant figures and labelled approximate. Yearly totals and peaks come
  exactly from the report.
* ``machine-learning/diabetes/results/<dataset>/descriptive_dev_seed20261130.json``
  (W1): outcome shares by age and BMI band on development rows, with the small-cell
  suppression already applied.

Nothing user-specific; no rows of any dataset. Output (committed):
``frontend/src/results/analytics.json``.

Usage (from machine-learning/covid):
    PYTHONPATH=src python -m covid_ml.export_app
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import sys
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = PKG_ROOT.parents[1]
COVID_RESULTS = PKG_ROOT / "results" / "who_weekly"
DIABETES_RESULTS = REPO_ROOT / "machine-learning" / "diabetes" / "results"
DEFAULT_OUT = REPO_ROOT / "frontend" / "src" / "results" / "analytics.json"
SPLIT_SEED = 20261130
DESCRIPTIVE = (("cdc_binary", "CDC BRFSS 2015 health indicators"), ("early_stage", "Early Stage Diabetes Risk Prediction"),
               ("pima", "Pima Indians Diabetes"))
SHOWN_HORIZONS = (1, 4)
STATUS = ("Aggregate analytics from committed records. Reported counts and sample shares, not infections, "
          "prevalence or anyone's risk. Research prototype; not for medical use.")
# Greek versions of the sentences the app shows (DRAFT: reviewed by Alice, docs/TRANSLATION_REVIEW.md).
# Country names are translated in the app by ISO code; the WHO citation stays in its original form.
EL = {
    STATUS: "Συγκεντρωτική ανάλυση από τις αποθηκευμένες εγγραφές. Δηλωμένοι αριθμοί και ποσοστά δείγματος· όχι "
            "λοιμώξεις, επιπολασμός ή κίνδυνος κάποιου ατόμου. Ερευνητικό πρωτότυπο· όχι για ιατρική χρήση.",
    "CDC BRFSS 2015 health indicators": "Δείκτες υγείας CDC BRFSS 2015",
    "Early Stage Diabetes Risk Prediction": "Πρόβλεψη κινδύνου διαβήτη σε πρώιμο στάδιο (Early Stage)",
    "Pima Indians Diabetes": "Διαβήτης στους Ινδιάνους Pima",
}


def bilingual(text: str) -> dict:
    if text not in EL:
        raise ValueError(f"No Greek version for app text: {text!r}. Add it to export_app.EL.")
    return {"en": text, "el": EL[text]}


def _sig3(x: float) -> int:
    if x <= 0:
        return 0
    digits = 3 - int(math.floor(math.log10(x))) - 1
    return int(round(round(x, digits)))  # counts are whole numbers


def _r(x, nd=4):
    return None if x is None else round(float(x), nd)


def covid_summary(results: Path = COVID_RESULTS) -> dict:
    report = json.loads((results / "who_weekly_report.json").read_text())
    weekly: dict[str, list] = {}
    with gzip.open(results / "forecasts.csv.gz", "rt", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["analysis"] == "primary" and row["h"] == "1" and row["model"] == "naive":
                weekly.setdefault(row["country"], []).append(
                    {"week": row["target_date"], "cases": _sig3(math.expm1(float(row["actual"])))})
    countries = []
    for cc, res in report["analyses"]["primary"].items():
        d = res["descriptive"]
        countries.append({
            "code": cc, "country": d["country"], "start": d["start"], "end": d["end"], "weeks": d["weeks"],
            "total_cases": d["total_cases"], "total_deaths_reported": d["total_deaths_reported"],
            "deaths_missing_weeks": d["deaths_missing_weeks"], "peak_week": d["peak_week"],
            "peak_cases": d["peak_cases"], "cases_by_year": d["cases_by_year"],
            "weekly_cases_approx": sorted(weekly[cc], key=lambda r: r["week"]),
            "forecast": [{"h": r["h"], "model": r["model"], "n_origins": r["n_origins"], "mae_log": _r(r["mae_log"]),
                          "mase": _r(r["mase"], 2), "diff_vs_naive": _r(r["diff_mae_log_vs_naive"]),
                          "lo": _r(r["diff_lo"]), "hi": _r(r["diff_hi"])}
                         for r in res["forecast"] if r["h"] in SHOWN_HORIZONS],
        })
    return {"citation": report["citation"], "data_sha256": report["data"]["sha256"][:12],
            "code": (report["git"]["commit"] or "")[:10], "window": report["protocol"]["analyses"]["primary"]["window"],
            "min_train_weeks": report["protocol"]["min_train_weeks"], "countries": countries}


def _bands(rows: list[dict]) -> list[dict]:
    return [{"band": r["band"], "suppressed": True} if r.get("suppressed") else
            {"band": r["band"], "n": r["n"], "share": _r(r["proportion"]), "lo": _r(r["lo"]), "hi": _r(r["hi"])}
            for r in rows]


def age_bmi_summary(results: Path = DIABETES_RESULTS, seed: int = SPLIT_SEED) -> list[dict]:
    out = []
    for ds, title in DESCRIPTIVE:
        rec = json.loads((results / ds / f"descriptive_dev_seed{seed}.json").read_text())
        t = rec["tables"]
        out.append({"id": ds, "title": bilingual(title), "rows": t["overall"]["n"], "overall_share": _r(t["overall"]["proportion"]),
                    "by_age": _bands(t["by_age"]), "by_bmi": _bands(t["by_bmi"]) if "by_bmi" in t else None,
                    "min_cell": rec["method"]["min_cell"], "code": (rec["git"]["commit"] or "")[:10]})
    return out


def build(covid_results: Path = COVID_RESULTS, diabetes_results: Path = DIABETES_RESULTS) -> dict:
    return {
        "status": bilingual(STATUS),
        "covid": covid_summary(covid_results),
        "age_bmi": age_bmi_summary(diabetes_results),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="W7: analytics data for the app (committed records only)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    try:
        data = build()
    except (FileNotFoundError, KeyError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data, indent=1) + "\n")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
