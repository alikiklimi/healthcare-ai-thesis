"""WP11 part B: tables and figures are read faithfully from the committed records."""
import hashlib
import json

import pytest

from thesis_report import tables as T

DS = T.DATASETS


def _rows(table, **match):
    cols = table.columns
    return [r for r in table.rows if all(r[cols.index(k)] == v for k, v in match.items())]


def test_every_table_builds_with_rows_and_sources():
    for t in T.all_tables():
        assert t.rows, t.id
        assert t.sources and all(p.is_file() for p in t.sources), t.id
        assert all(len(r) == len(t.columns) for r in t.rows), t.id


def test_d5_table_matches_the_records_and_the_work_log():
    t = T.t2_d5_results()
    for ds in DS:
        rec = T.load(T.d5_path(ds))
        sel = T.selected_model(rec)
        starred = [r for r in _rows(t, Dataset=T.DATASET_LABEL[ds]) if r[1].endswith("★")]
        assert [r[1] for r in starred] == [T.MODEL_LABEL[sel] + " ★"]  # exactly the CV-selected model
        for res in rec["results"]:
            label = T.MODEL_LABEL[res["model"]] + (" ★" if res["model"] == sel else "")
            (row,) = _rows(t, Dataset=T.DATASET_LABEL[ds], Model=label)
            assert row[3] == T.ci(res["policies"]["default"]["metrics"]["pr_auc"])
    # Anchor against the numbers reported in the work log (2026-12-03, D5 results).
    (cdc,) = _rows(t, Dataset="CDC BRFSS 2015", Model="Hist. gradient boosting ★")
    assert cdc[3] == "0.433 [0.421, 0.445]"
    assert "not confirmatory" in t.caption


def test_paired_table_flags_only_intervals_that_exclude_zero():
    t = T.t3_paired()
    total = sum(len(T.load(T.d5_path(ds))["paired_vs_baseline"]) for ds in DS)
    assert len(t.rows) == total
    (hgb,) = _rows(t, Dataset="CDC BRFSS 2015", Model="Hist. gradient boosting", Metric="PR-AUC")
    assert hgb[3] == "+0.027 [+0.021, +0.032]" and hgb[4] == "yes"
    (svm,) = _rows(t, Dataset="CDC BRFSS 2015", Model="SVM (RBF)", Metric="PR-AUC")
    assert svm[4] == "no"


def test_policy_table_uses_the_selected_model_only():
    t = T.t4_policies()
    for ds in DS:
        sel = T.MODEL_LABEL[T.selected_model(T.load(T.d5_path(ds)))]
        assert {r[1] for r in _rows(t, Dataset=T.DATASET_LABEL[ds])} == {sel}
        assert len(_rows(t, Dataset=T.DATASET_LABEL[ds])) == 3


def test_dermatology_tables_match_the_cv_summary():
    t6, t7 = T.t6_derm_cv(), T.t7_derm_classes()
    (resnet,) = _rows(t6, Model="ResNet-18 (fine-tuned)")
    assert resnet[3] == "0.766 ± 0.019"
    assert resnet[7] == "11, 6, 14, 14, 10"
    assert "do not use the ISIC 2018 test set" in t6.caption and "T10" in t6.caption
    assert t7.columns[1:] == list(T.DERM_CLASSES)


def test_dermatology_test_tables_match_the_holdout_record():
    """T10/T11: the one-time ISIC 2018 result, read from the hold-out record (numbers as in the WORK_LOG)."""
    t10, t11 = T.t10_derm_test(), T.t11_derm_test_classes()
    (row,) = t10.rows
    cols = t10.columns
    assert row[cols.index("Model")] == "ResNet-18 (fine-tuned)"
    assert row[cols.index("CV balanced acc.")] == "0.766 ± 0.019"
    assert row[cols.index("Test balanced acc. [95% CI]")] == "0.774 [0.735, 0.810]"
    assert row[cols.index("Macro-F1 [95% CI]")] == "0.708 [0.667, 0.742]"
    assert row[cols.index("Macro AUROC (OvR) [95% CI]")] == "0.960 [0.952, 0.967]"
    assert row[cols.index("Accuracy [95% CI]")] == "0.758 [0.733, 0.782]"
    assert row[cols.index("Test images / lesions")] == "1,511 / 1,222"
    assert "not independent external validation" in t10.caption and "ISIC_0035068" in t10.caption
    assert [r[0] for r in t11.rows] == list(T.DERM_CLASSES)
    (mel,) = _rows(t11, Class="mel")
    assert mel[1:] == ["171", "0.696 [0.616, 0.777]", "0.447 [0.377, 0.522]"]
    assert T.DERM_HOLDOUT in t10.sources and T.DERM_HOLDOUT in t11.sources


def test_dataset_table_and_readme_say_the_dermatology_test_was_used_once():
    (derm,) = _rows(T.t1_datasets(), Dataset="HAM10000")
    assert derm[4] == "1,511 images (ISIC 2018)" and "T10" in derm[2]
    from thesis_report.i18n import TEXT
    for lang in ("en", "el"):
        assert "T10" in TEXT[lang]["readme"]["intro"]
    assert "has not been used" not in TEXT["en"]["readme"]["intro"]


def test_small_cells_stay_suppressed():
    t = T.t8_descriptive()
    rec = T.load(T.descriptive_path("pima"))
    suppressed = [b for b in rec["tables"]["by_bmi"] if b.get("suppressed")]
    assert suppressed, "fixture: Pima has a suppressed BMI band"
    for b in suppressed:
        (row,) = _rows(t, Dataset="Pima", Grouping="BMI", Band=b["band"])
        assert row[4] == "suppressed (n < 10)"


def test_covid_table_handles_the_baseline_and_cites_who():
    t = T.t9_covid()
    assert all(r[6] == "—" for r in t.rows if r[2] == "Naive")
    assert "World Health Organization" in t.caption


def test_csv_round_trips():
    import csv
    import io
    t = T.t2_d5_results()
    rows = list(csv.reader(io.StringIO(t.csv())))
    assert rows[0] == t.columns and rows[1:] == t.rows


# ── figures and the committed output (need matplotlib) ───────────────────────

def test_figures_render_deterministically(tmp_path):
    pytest.importorskip("matplotlib")
    from thesis_report.figures import all_figures
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    for f in all_figures():
        paths = f.save(tmp_path / "a")
        assert all(p.stat().st_size > 1000 for p in paths), f.id
    first = all_figures()[0]
    svg_a = (tmp_path / "a" / f"{first.stem}.svg").read_bytes()
    svg_b = first.save(tmp_path / "b")[1].read_bytes()
    assert svg_a == svg_b


def test_confusion_figure_uses_row_shares_of_the_holdout_matrix():
    pytest.importorskip("matplotlib")
    from thesis_report.figures import all_figures, confusion_shares
    held = T.load(T.DERM_HOLDOUT)
    shares = confusion_shares(held)
    i = T.DERM_CLASSES.index("mel")
    assert shares[i][i] == pytest.approx(119 / 171)  # = test recall of mel (T11)
    assert all(sum(row) == pytest.approx(1) for row in shares)
    (f9,) = [f for f in all_figures() if f.id == "F9"]
    assert f9.sources == [T.DERM_HOLDOUT]


def test_committed_thesis_outputs_are_up_to_date():
    pytest.importorskip("matplotlib")
    from thesis_report import build
    assert build.main(["--check"]) == 0


def test_manifest_hashes_match_the_records():
    from thesis_report import build
    manifest = json.loads((build.DEFAULT_OUT / "MANIFEST.json").read_text())
    entries = [s for group in ("tables", "figures") for item in manifest[group] for s in item["sources"]]
    assert entries
    for s in entries:
        path = T.REPO_ROOT / s["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == s["sha256"], s["path"]


# ── Greek version ────────────────────────────────────────────────────────────

def _keys(d, prefix=""):
    out = set()
    for k, v in d.items():
        out.add(prefix + k)
        if isinstance(v, dict):
            out |= _keys(v, prefix + k + ".")
    return out


def test_every_english_text_has_a_greek_version():
    from thesis_report.i18n import TEXT
    assert _keys(TEXT["en"]) == _keys(TEXT["el"])
    for tid, (_, _, cols) in TEXT["en"]["tables"].items():
        assert len(TEXT["el"]["tables"][tid][2]) == len(cols), tid


def _digits(cell: str) -> list[str]:
    """The signed numbers in a cell, independent of decimal/thousands separators."""
    import re
    return [re.sub(r"[.,]", "", tok) for tok in re.findall(r"[+\-−]?\d[\d.,]*", cell)]


def test_greek_tables_have_the_same_numbers_as_english():
    for make in T.TABLES:
        en, el = make("en"), make("el")
        assert en.id == el.id and len(en.rows) == len(el.rows) and len(en.columns) == len(el.columns)
        for r_en, r_el in zip(en.rows, el.rows):
            assert [_digits(c) for c in r_en] == [_digits(c) for c in r_el], (en.id, r_en, r_el)


def test_greek_number_format():
    t = T.t2_d5_results("el")
    (cdc,) = [r for r in t.rows if r[0] == "CDC BRFSS 2015" and r[1].endswith("★")]
    assert cdc[1] == "Ενίσχυση κλίσης (hist. GB) ★"
    assert cdc[3] == "0,433 [0,421· 0,445]"
    t1 = T.t1_datasets("el")
    assert t1.rows[0][3] == "202.944" and t1.rows[0][5] == "13,9%"
    assert "όχι επιβεβαιωτικό" in t1.rows[2][2]
    t8 = T.t8_descriptive("el")
    assert any(r[2] == "18,5-<25" for r in t8.rows)


def test_greek_csv_uses_semicolons_and_round_trips():
    import csv
    import io
    t = T.t2_d5_results("el")
    rows = list(csv.reader(io.StringIO(t.csv()), delimiter=";"))
    assert rows[0] == t.columns and rows[1:] == t.rows


def test_greek_number_helper():
    from thesis_report.i18n import number
    assert number(1234.5678, 3, "el") == "1.234,568"
    assert number(-0.0123, 3, "el", signed=True) == "-0,012"
    assert number(1234.5678, 3, "en") == "1,234.568"
