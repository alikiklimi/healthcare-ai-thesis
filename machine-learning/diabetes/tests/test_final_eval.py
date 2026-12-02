"""D5 final-test evaluation on synthetic data only (no real dataset)."""
import gzip
import json

import numpy as np
import pytest

from diabetes_ml import final_eval
from diabetes_ml.benchmark import CVConfig, run_dataset as run_cv
from diabetes_ml.datasets import load_dataset
from diabetes_ml.final_eval import FinalEvalError, default_threshold, record_path, run_dataset
from diabetes_ml.splits import dev_test_split, make_groups

FAST = CVConfig(outer_splits=3, outer_repeats=1, inner_splits=2)
MODELS = ("dummy", "logreg", "tree")


@pytest.fixture
def prepared(pima_root, tmp_path):
    """A synthetic dataset whose split was frozen by a development CV run (as in reality)."""
    root, spec = pima_root
    out = tmp_path / "results"
    cv_path = run_cv(spec.id, data_root=root, out_dir=out, models=MODELS, seed=11, n_jobs=1, spec=spec, cfg=FAST)
    return root, spec, out, json.loads(cv_path.read_text())["run_id"]


def _final(prepared, **kw):
    root, spec, out, cv_id = prepared
    args = dict(data_root=root, out_dir=out, models=MODELS, seed=11, n_jobs=1, n_boot=200, spec=spec, cfg=FAST,
                cv_record=cv_id, require_clean=False, log=lambda s: None)
    return run_dataset(spec.id, **(args | kw))


def test_writes_complete_record_scores_and_summary(prepared):
    path = _final(prepared)
    rec = json.loads(path.read_text())
    assert rec["status"].startswith("FINAL TEST") and rec["caveat"]  # pima carries the Experiment 0 caveat
    assert [r["model"] for r in rec["results"]] == list(MODELS)
    lr = rec["results"][1]
    assert set(lr["policies"]) == {"default", "max_f1", "recall_0.80"}
    pr = lr["policies"]["default"]["metrics"]["pr_auc"]
    assert pr["lo"] <= pr["point"] <= pr["hi"] and lr["calibration"] is not None
    assert {(p["a"], p["metric"]) for p in rec["paired_vs_baseline"]} == {("tree", "pr_auc"), ("tree", "roc_auc")}
    assert rec["cv_selected"]["model"] in MODELS[1:]
    assert rec["dataset"]["test_rows"] == rec["split"]["n_test"]
    with gzip.open(path.with_name(rec["test_scores_file"]), "rt") as handle:
        rows = handle.read().splitlines()
    assert rows[0] == "row_index,y,dummy,logreg,tree" and len(rows) == rec["dataset"]["test_rows"] + 1
    assert path.with_suffix(".md").read_text().startswith("# Final test")


def test_runs_only_once(prepared):
    _final(prepared)
    with pytest.raises(FinalEvalError, match="runs once"):
        _final(prepared)


def test_refuses_dirty_code(prepared, monkeypatch):
    monkeypatch.setattr(final_eval, "git_state", lambda: {"commit": "abc", "dirty": True})
    with pytest.raises(FinalEvalError, match="not committed"):
        _final(prepared, require_clean=True)
    assert not record_path(prepared[2], prepared[1].id, 11).exists()


def test_refuses_missing_or_changed_split(prepared):
    root, spec, out, _ = prepared
    split = out / spec.id / "split_seed11.json"
    record = json.loads(split.read_text())
    record["test_fingerprint"] = "0" * 64
    split.write_text(json.dumps(record))
    with pytest.raises(FinalEvalError, match="does not match"):
        _final(prepared)
    split.unlink()
    with pytest.raises(FinalEvalError, match="never creates a split"):
        _final(prepared)
    assert not split.exists()


def test_test_rows_never_reach_fitting_or_threshold_selection(prepared, monkeypatch):
    root, spec, *_ = prepared
    X, y, _ = load_dataset(spec, root)
    _, test_idx = dev_test_split(y, make_groups(X, True), seed=11)
    test_rows = {tuple(r) for r in X.iloc[test_idx].to_numpy()}
    seen, real = [], final_eval.fit_final

    def spy(family, spec_, X_dev, *args, **kwargs):
        seen.extend(tuple(r) for r in X_dev.to_numpy())
        return real(family, spec_, X_dev, *args, **kwargs)

    monkeypatch.setattr(final_eval, "fit_final", spy)
    _final(prepared)
    assert seen and test_rows.isdisjoint(seen)


def test_all_fitting_happens_before_any_test_scoring(prepared, monkeypatch):
    calls = []
    for name in ("fit_final", "score_test"):
        real = getattr(final_eval, name)
        monkeypatch.setattr(final_eval, name, lambda *a, _r=real, _n=name, **k: calls.append(_n) or _r(*a, **k))
    _final(prepared)
    assert calls == ["fit_final"] * 3 + ["score_test"] * 3


def test_default_threshold_matches_predict():
    class Proba:
        def predict_proba(self):
            pass
    t = default_threshold(Proba())
    assert 0.5 < t and not 0.5 >= t
    scores = np.array([0.5, np.nextafter(0.5, 1), 0.7])
    assert ((scores >= t).astype(int) == [0, 1, 1]).all()
    assert default_threshold(object()) > 0.0


def test_grouped_dataset_uses_cluster_bootstrap(early_root, tmp_path):
    root, spec = early_root
    out = tmp_path / "r"
    cv = run_cv(spec.id, data_root=root, out_dir=out, models=("dummy", "logreg"), seed=11, n_jobs=1, spec=spec, cfg=FAST)
    path = run_dataset(spec.id, data_root=root, out_dir=out, models=("dummy", "logreg"), seed=11, n_jobs=1,
                       n_boot=100, spec=spec, cfg=FAST, cv_record=json.loads(cv.read_text())["run_id"],
                       require_clean=False, log=lambda s: None)
    rec = json.loads(path.read_text())
    assert rec["results"][0]["bootstrap"]["resampling"] == "cluster"
    assert rec["dataset"]["test_groups"] < rec["dataset"]["test_rows"]  # duplicates move together
    assert rec["caveat"] is None


def test_git_state_detects_untracked_package_code(tmp_path):
    """Regression: the untracked-code check once pointed at a non-existent path."""
    import subprocess

    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q")
    git("-c", "user.email=t@example.invalid", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "init")
    assert final_eval.git_state(tmp_path)["dirty"] is False
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "new.py").write_text("x = 1\n")
    assert final_eval.git_state(tmp_path)["dirty"] is True
    assert final_eval.ML_ROOT.name == "diabetes" and (final_eval.ML_ROOT / "src").is_dir()


def test_summary_shows_default_rule_not_float_edge():
    from diabetes_ml.final_eval import _threshold_label
    assert _threshold_label("default", float(np.nextafter(0.0, 1.0)), "decision_function") == "> 0 (predict)"
    assert _threshold_label("default", float(np.nextafter(0.5, 1.0)), "probability") == "> 0.5 (predict)"
    assert _threshold_label("max_f1", 0.23456, "probability") == "0.2346"
