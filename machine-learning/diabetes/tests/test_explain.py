"""WP3 explanations on synthetic data only (no real dataset)."""
import json

import numpy as np
import pytest

from diabetes_ml import explain
from diabetes_ml.benchmark import CVConfig, run_dataset as run_cv
from diabetes_ml.datasets import load_dataset
from diabetes_ml.final_eval import FinalEvalError, run_dataset as run_final
from diabetes_ml.splits import dev_test_split, make_groups

FAST = CVConfig(outer_splits=3, outer_repeats=1, inner_splits=2)
SMALL = dict(n_explain=30, n_background=20, n_perm=4)


def test_exact_for_a_linear_model():
    rng = np.random.default_rng(0)
    w = np.array([1.5, -2.0, 0.0, 0.7])
    X, bg = rng.normal(size=(10, 4)), rng.normal(size=(25, 4))
    phi, base = explain.permutation_shap(lambda Z: Z @ w + 3.0, X, bg, n_perm=2, seed=1)
    assert phi == pytest.approx(w * (X - bg.mean(axis=0)))
    assert base == pytest.approx(bg.mean(axis=0) @ w + 3.0)
    assert np.allclose(phi[:, 2], 0)  # a feature the model ignores gets nothing


def test_interaction_is_shared_and_values_add_up():
    X = np.array([[2.0, 3.0, 5.0]])
    phi, base = explain.permutation_shap(lambda Z: Z[:, 0] * Z[:, 1], X, np.zeros((1, 3)), n_perm=2)
    assert phi[0] == pytest.approx([3.0, 3.0, 0.0]) and base == 0.0  # x0*x1 split equally
    rng = np.random.default_rng(2)
    X, bg = rng.normal(size=(8, 5)), rng.normal(size=(15, 5))
    f = lambda Z: np.sin(Z[:, 0]) * Z[:, 1] + Z[:, 2] ** 2 - Z[:, 3] * Z[:, 4]  # noqa: E731
    phi, base = explain.permutation_shap(f, X, bg, n_perm=6, seed=3)
    assert phi.sum(axis=1) == pytest.approx(f(X) - base)  # additivity holds exactly
    with pytest.raises(ValueError, match="even"):
        explain.permutation_shap(f, X, bg, n_perm=3)


@pytest.fixture
def d5_done(pima_root, tmp_path):
    """Synthetic data with a frozen split, a CV record and a D5 record, as in reality."""
    root, spec = pima_root
    out = tmp_path / "results"
    models = ("dummy", "logreg", "tree")
    cv = run_cv(spec.id, data_root=root, out_dir=out, models=models, seed=11, n_jobs=1, spec=spec, cfg=FAST)
    run_final(spec.id, data_root=root, out_dir=out, models=models, seed=11, n_jobs=1, n_boot=50, spec=spec,
              cfg=FAST, cv_record=json.loads(cv.read_text())["run_id"], require_clean=False, log=lambda s: None)
    return root, spec, out


def _explain(d5_done, **kw):
    root, spec, out = d5_done
    args = dict(data_root=root, out_dir=out, seed=11, spec=spec, large=False, require_clean=False,
                log=lambda s: None) | SMALL
    return explain.run_dataset(spec.id, **(args | kw))


def test_writes_aggregate_record_for_selected_and_baseline(d5_done):
    path = _explain(d5_done)
    rec = json.loads(path.read_text())
    d5 = json.loads((path.parent / "final_test_seed11.json").read_text())
    names = [m["model"] for m in rec["models"]]
    assert names[0] == d5["cv_selected"]["model"] and "logreg" in names and len(set(names)) == len(names)
    m = rec["models"][0]
    assert m["max_additivity_error"] < 1e-8 and m["n_explained"] == 30
    assert [f["rank"] for f in m["features"]] == list(range(1, 9))
    assert all(f["mean_abs_lo"] <= f["mean_abs_shap"] <= f["mean_abs_hi"] for f in m["features"])
    assert rec["method"]["per_row_values_saved"] is False and rec["caveat"]  # Pima caveat carried over
    assert rec["coding"]["note"].startswith("Numeric") and rec["coding"]["mapped"] == []
    assert path.with_suffix(".md").read_text().startswith("# Model explanations")


def test_only_development_rows_are_explained(d5_done, monkeypatch):
    root, spec, _ = d5_done
    X, y, _ = load_dataset(spec, root)
    _, test_idx = dev_test_split(y, make_groups(X, spec.group_duplicates), seed=11)
    test_rows = {tuple(r) for r in X.iloc[test_idx].to_numpy()}
    seen, real = [], explain.explain_model
    monkeypatch.setattr(explain, "explain_model",
                        lambda model, X_dev, *a: seen.extend(map(tuple, X_dev.to_numpy())) or real(model, X_dev, *a))
    _explain(d5_done)
    assert seen and test_rows.isdisjoint(seen)


def test_refuses_dirty_code_and_missing_d5(d5_done, monkeypatch):
    root, spec, out = d5_done
    monkeypatch.setattr(explain, "git_state", lambda: {"commit": "abc", "dirty": True})
    with pytest.raises(FinalEvalError, match="not committed"):
        _explain(d5_done, require_clean=True)
    (out / spec.id / "final_test_seed11.json").unlink()
    with pytest.raises(FinalEvalError, match="D5 record"):
        _explain(d5_done)


def test_coding_groups_value_maps():
    from diabetes_ml.datasets import SPECS
    c = explain.coding(SPECS["early_stage"])
    by_values = {g["values"]: g["features"] for g in c["mapped"]}
    assert by_values["Female = 0, Male = 1"] == ["Gender"] and "Polyuria" in by_values["No = 0, Yes = 1"]
    assert "class" not in sum(by_values.values(), [])  # the target is not a feature
    cdc = explain.coding(SPECS["cdc_binary"])["note"]
    assert "Sex 0 = female, 1 = male" in cdc and "1 = excellent ... 5 = poor" in cdc and "TO_VERIFY" not in cdc
