"""W7 analytics export: built only from committed records."""
import json

import pytest

from covid_ml import export_app


def test_committed_analytics_json_matches_the_records():
    committed = json.loads(export_app.DEFAULT_OUT.read_text())
    assert committed == json.loads(json.dumps(export_app.build()))


def test_weekly_counts_agree_with_the_exact_report_values():
    data = export_app.build()
    for c in data["covid"]["countries"]:
        weeks = c["weekly_cases_approx"]
        assert [w["week"] for w in weeks] == sorted(w["week"] for w in weeks)
        assert weeks[-1]["week"] == c["end"]  # series runs to the end of the window
        if c["peak_week"] >= weeks[0]["week"]:  # peak inside the plotted part: approx matches exact to 3 s.f.
            peak = next(w["cases"] for w in weeks if w["week"] == c["peak_week"])
            assert abs(peak - c["peak_cases"]) <= 0.005 * c["peak_cases"]
        assert {r["h"] for r in c["forecast"]} == set(export_app.SHOWN_HORIZONS)


def test_suppressed_bands_stay_suppressed_and_no_rows_are_exported():
    data = export_app.build()
    pima = next(d for d in data["age_bmi"] if d["id"] == "pima")
    assert pima["by_bmi"][0] == {"band": "<18.5", "suppressed": True}
    early = next(d for d in data["age_bmi"] if d["id"] == "early_stage")
    assert early["by_bmi"] is None  # no BMI in that dataset
    text = json.dumps(data)
    assert "positives" not in text and "Glucose" not in text


def test_three_significant_figures():
    assert export_app._sig3(241321.4) == 241000
    assert export_app._sig3(6884) == 6880
    assert export_app._sig3(12.6) == 13
    assert export_app._sig3(0) == 0


def test_app_text_is_bilingual():
    data = export_app.build()
    for t in [data["status"]] + [d["title"] for d in data["age_bmi"]]:
        assert set(t) == {"en", "el"} and t["en"] != t["el"] and t["el"]
    with pytest.raises(ValueError, match="No Greek version"):
        export_app.bilingual("Untranslated")
