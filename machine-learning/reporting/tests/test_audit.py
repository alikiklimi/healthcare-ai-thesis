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
