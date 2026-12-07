"""WP11 audit on the committed records (no data needed) and the comparison logic."""
import json

import pytest

from thesis_report import audit, rerun


def test_committed_records_pass_the_audit():
    rows, problems = audit.run_audit()
    assert problems == []
    assert [r.record for r in rows if not r.ok] == []
    kinds = {r.kind for r in rows}
    assert {"development CV", "D5 final test", "SHAP (dev rows)", "model card", "WHO forecasting (W2/W3)"} <= kinds
    # Every dataset has exactly one CV record used by D5.
    used = [r for r in rows if r.kind == "development CV" and "used by D5" in r.notes]
    assert len(used) == 3


def test_committed_audit_report_is_up_to_date():
    rows, problems = audit.run_audit()
    assert audit.DEFAULT_OUT.read_text() == audit.render(rows, problems)


def test_unknown_or_unmerged_commits_fail():
    assert audit.commit_in_history("0" * 40) is False
    assert audit.commit_in_history("") is False


def test_a_tampered_split_is_detected(tmp_path, monkeypatch):
    src = audit.ML / "diabetes" / "results"
    for ds in ("pima",):
        (tmp_path / ds).mkdir()
        for f in (src / ds).iterdir():
            (tmp_path / ds / f.name).write_bytes(f.read_bytes())
    path = tmp_path / "pima" / "final_test_seed20261130.json"
    rec = json.loads(path.read_text())
    rec["split"]["test_fingerprint"] = "0" * 64
    path.write_text(json.dumps(rec))
    rows, _ = audit.audit_diabetes(tmp_path, audit.REGISTRY.read_text())
    d5 = next(r for r in rows if r.kind == "D5 final test")
    assert d5.checks["frozen split"] is False and not d5.ok


def test_compare_ignores_run_identity_but_not_numbers():
    a = {"run_id": "x-1", "git": {"commit": "a"}, "started_utc": "t1", "results": [{"pr_auc": 0.5, "total_fit_seconds": 3.0}]}
    b = {"run_id": "x-2", "git": {"commit": "b"}, "started_utc": "t2", "results": [{"pr_auc": 0.5, "total_fit_seconds": 9.0}]}
    assert rerun.compare(rerun.strip(a), rerun.strip(b)) == []
    b["results"][0]["pr_auc"] = 0.5000000001
    assert rerun.compare(rerun.strip(a), rerun.strip(b)) == [(".results[0].pr_auc", 0.5, 0.5000000001)]
    assert rerun.compare({"x": [1, 2]}, {"x": [1]}) == [(".x[len]", 2, 1)]


def test_rerun_refuses_to_write_into_results(tmp_path):
    with pytest.raises(SystemExit):
        rerun.main(["--data-root", str(tmp_path), "--work", str(audit.ML / "diabetes" / "results")])


def test_max_relative_difference_only_for_numeric_differences():
    assert rerun.max_relative_difference([]) == 0.0
    diffs = [(".a", 0.2, 0.2 * (1 + 1e-15)), (".b", 100.0, 100.0 + 1e-12)]
    assert rerun.max_relative_difference(diffs) == pytest.approx(1e-14, rel=1e-3)
    assert rerun.max_relative_difference(diffs + [(".c", "<missing>", 1.0)]) is None   # a field is missing
    assert rerun.max_relative_difference([(".x[len]", 2, 1)]) is None                    # a list changed length
    assert rerun.max_relative_difference([(".flag", True, False)]) is None              # booleans are not magnitudes


def test_check_records_the_size_of_numeric_differences(tmp_path, monkeypatch):
    monkeypatch.setattr(rerun, "REPO_ROOT", tmp_path)
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    a.write_text(json.dumps({"pr_auc": 0.5, "threshold": 0.20321976035659153}))
    b.write_text(json.dumps({"pr_auc": 0.5, "threshold": 0.20321976035659142}))
    entry = rerun.check("demo", a, b)
    assert entry["identical"] is False and entry["n_differences"] == 1
    assert entry["max_relative_difference"] == pytest.approx(5.5e-16, rel=0.05)


def test_render_shows_the_magnitude_but_keeps_the_exact_verdict():
    record = {"created_utc": "2026-12-05T17:55:38+00:00", "code": "b16f1ca75d", "python": "3.14.10",
              "datasets": ["cdc_binary"], "covid": False, "checks": [
                  {"check": "numeric", "committed": "x/a.json", "committed_code": "c", "identical": False,
                   "n_differences": 12, "max_relative_difference": 1.5e-15},
                  {"check": "structural", "committed": "x/b.json", "committed_code": "c", "identical": False,
                   "n_differences": 1, "max_relative_difference": None},
                  {"check": "older record", "committed": "x/c.json", "committed_code": "c", "identical": False,
                   "n_differences": 2},
                  {"check": "same", "committed": "x/d.json", "committed_code": "c", "identical": True,
                   "n_differences": 0, "max_relative_difference": 0.0}]}
    md = rerun.render(record)
    assert "| numeric | `a.json` (`c`) | **differs** (12 fields, numbers only; max relative difference 1.5e-15) |" in md
    assert "| structural | `b.json` (`c`) | **differs** (1 fields) |" in md
    assert "| older record | `c.json` (`c`) | **differs** (2 fields) |" in md
    assert "| same | `d.json` (`c`) | identical |" in md


def test_dermatology_run_identifiers_are_ignored_but_the_weights_hash_is_compared():
    a = {"refit": {"run_id": "r1", "commit": "aaa", "weights_sha256": "x"}, "weights_file": "runs/r1/model.pt"}
    b = {"refit": {"run_id": "r2", "commit": "bbb", "weights_sha256": "y"}, "weights_file": "runs/r2/model.pt"}
    assert rerun.compare(rerun.strip(a), rerun.strip(b)) == [(".refit.weights_sha256", "x", "y")]


def test_check_reads_the_committed_code_from_provenance(tmp_path, monkeypatch):
    monkeypatch.setattr(rerun, "REPO_ROOT", tmp_path)
    a = tmp_path / "a.json"
    a.write_text(json.dumps({"provenance": {"git": {"commit": "fbf691bf13cd", "dirty": False}}, "x": 1}))
    assert rerun.check("derm", a, a)["committed_code"] == "fbf691bf13"


def test_render_says_whether_dermatology_was_rerun():
    record = {"created_utc": "2026-12-07T12:00:00+00:00", "code": "abc", "python": "3.14.10", "datasets": [],
              "covid": False, "dermatology": True, "checks": []}
    assert "Dermatology: yes" in rerun.render(record)


def test_dermatology_flag_runs_only_the_dermatology_rerun(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(rerun, "current_git_state", lambda dermatology_only: {"commit": "abc", "dirty": False})
    monkeypatch.setattr(rerun, "rerun_dermatology", lambda data_root, work, log, clean=True: calls.append(clean) or [])
    monkeypatch.setattr(rerun, "rerun_diabetes", lambda *a, **k: pytest.fail("diabetes must not run"))
    monkeypatch.setattr(rerun, "rerun_covid", lambda *a, **k: pytest.fail("covid must not run"))
    assert rerun.main(["--data-root", str(tmp_path), "--work", str(tmp_path / "w"), "--datasets", "--no-covid",
                       "--dermatology", "--dry-run"]) == 0
    assert calls == [False]


def test_check_accepts_a_record_that_is_a_list(tmp_path, monkeypatch):
    monkeypatch.setattr(rerun, "REPO_ROOT", tmp_path)
    a = tmp_path / "cv_summary.json"
    a.write_text(json.dumps([{"setting": {"model": "resnet18"}, "mean": 0.766}]))
    entry = rerun.check("derm cv summary", a, a)
    assert entry["identical"] is True and entry["committed_code"] == ""
