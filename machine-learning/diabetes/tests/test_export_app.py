"""WP4 app exports: synthetic data for the parameters, committed records for the summary."""
import json

import numpy as np
import pytest

from diabetes_ml import export_app
from diabetes_ml.benchmark import CVConfig, DEFAULT_RESULTS, run_dataset as run_cv
from diabetes_ml.final_eval import run_dataset as run_final

FAST = CVConfig(outer_splits=3, outer_repeats=1, inner_splits=2)


@pytest.fixture
def d5_logreg(pima_root, tmp_path):
    """Synthetic Pima-shaped data whose D5 record selects logreg (as the real one does)."""
    root, spec = pima_root
    out = tmp_path / "results"
    models = ("dummy", "logreg")
    cv = run_cv(spec.id, data_root=root, out_dir=out, models=models, seed=11, n_jobs=1, spec=spec, cfg=FAST)
    run_final(spec.id, data_root=root, out_dir=out, models=models, seed=11, n_jobs=1, n_boot=50, spec=spec,
              cfg=FAST, cv_record=json.loads(cv.read_text())["run_id"], require_clean=False, log=lambda s: None)
    return root, spec, out


def test_exported_formula_reproduces_the_pipeline(d5_logreg, monkeypatch):
    root, spec, out = d5_logreg
    fitted = {}
    real = export_app.rebuild

    def spy(*args, **kwargs):
        model = real(*args, **kwargs)
        fit = model.fit
        model.fit = lambda X, y: fitted.update(model=model, X=X) or fit(X, y)
        return model

    monkeypatch.setattr(export_app, "rebuild", spy)
    params = export_app.export_params(root, out, seed=11, spec=spec)
    split = json.loads((out / spec.id / "split_seed11.json").read_text())
    assert params["provenance"]["development_rows"] == split["n_dev"] == len(fitted["X"])  # development rows only
    assert params["provenance"]["max_parity_gap_dev"] < 1e-9
    assert [f["name"] for f in params["features"]] == list(spec.features)
    assert {f["name"] for f in params["features"] if f["zero_is_missing"]} == set(spec.zero_as_missing)
    X = fitted["X"].to_numpy().copy()
    X[:5, 4] = 0  # Insulin 0 = not measured → median
    z = export_app.linear_scores(params, X)
    assert np.allclose(z, fitted["model"].decision_function(fitted["X"].assign(Insulin=X[:, 4])), atol=1e-9)


def test_refuses_when_logreg_was_not_selected(d5_logreg):
    root, spec, out = d5_logreg
    path = out / spec.id / "final_test_seed11.json"
    rec = json.loads(path.read_text())
    rec["cv_selected"]["model"] = "tree"
    path.write_text(json.dumps(rec))
    with pytest.raises(export_app.ExportError, match="not logreg"):
        export_app.export_params(root, out, seed=11, spec=spec)


def test_committed_app_summary_matches_the_records():
    """The JSON the app ships must be exactly what the committed records give."""
    committed = json.loads(export_app.DEFAULT_SUMMARY.read_text())
    assert committed == json.loads(json.dumps(export_app.summary(DEFAULT_RESULTS)))
    ids = [d["id"] for d in committed["datasets"]]
    assert ids == list(export_app.DATASET_ORDER)
    for d in committed["datasets"]:
        assert sum(m["selected"] for m in d["models"]) == 1
        assert "intercept" not in json.dumps(d) and "coef" not in json.dumps(d)  # no fitted parameters


def test_app_text_is_bilingual():
    """Every sentence the app shows exists in English and Greek; a missing Greek version fails."""
    summary = export_app.summary(DEFAULT_RESULTS)
    texts = [summary["status"]] + [d[k] for d in summary["datasets"] for k in ("title", "role", "caveat", "coding_note")]
    for t in filter(None, texts):
        assert set(t) == {"en", "el"} and t["en"] and t["el"] and t["en"] != t["el"]
    with pytest.raises(export_app.ExportError, match="No Greek version"):
        export_app.bilingual("A sentence nobody translated.")
