import json

import numpy as np
import pytest

from diabetes_ml import benchmark
from diabetes_ml.benchmark import CVConfig, run_dataset
from diabetes_ml.datasets import load_dataset
from diabetes_ml.models import MODEL_ORDER, get_families
from diabetes_ml.splits import dev_test_split, make_groups

FAST = CVConfig(outer_splits=3, outer_repeats=1, inner_splits=2)


def _run(root, spec, out, models=("dummy", "logreg")):
    return run_dataset(spec.id, data_root=root, out_dir=out, models=models, seed=11,
                       n_jobs=1, spec=spec, cfg=FAST)


def test_run_writes_complete_report(pima_root, tmp_path):
    root, spec = pima_root
    path = _run(root, spec, tmp_path / "results")
    report = json.loads(path.read_text())
    assert report["status"].startswith("PROVISIONAL")
    assert report["environment"]["scikit_learn"]
    assert report["cv"]["selection_scoring"] == "average_precision"
    assert report["cv"]["zero_as_missing_in_pipeline"] == list(spec.zero_as_missing)
    assert [r["model"] for r in report["results"]] == ["dummy", "logreg"]
    logreg = report["results"][1]
    assert len(logreg["folds"]) == 3 and logreg["folds"][0]["best_params"]
    assert 0 <= logreg["summary"]["pr_auc"]["mean"] <= 1
    assert path.with_suffix(".md").read_text().startswith("# Benchmark")
    assert "test_indices" not in report["split"]


def test_test_rows_are_never_used_for_fitting_or_scoring(pima_root, tmp_path, monkeypatch):
    root, spec = pima_root
    X, y, _ = load_dataset(spec, root)
    _, test_idx = dev_test_split(y, make_groups(X, True), seed=11)
    test_rows = {tuple(r) for r in X.iloc[test_idx].to_numpy()}
    seen = []
    real = benchmark.evaluate_family

    def spy(family, spec_, X_dev, *args, **kwargs):
        seen.extend(tuple(r) for r in X_dev.to_numpy())
        return real(family, spec_, X_dev, *args, **kwargs)

    monkeypatch.setattr(benchmark, "evaluate_family", spy)
    _run(root, spec, tmp_path / "results", models=("logreg",))
    assert seen and test_rows.isdisjoint(seen)


def test_split_is_frozen_and_rerun_is_reproducible(pima_root, tmp_path):
    root, spec = pima_root
    out = tmp_path / "results"
    a = json.loads(_run(root, spec, out).read_text())
    split_file = out / spec.id / "split_seed11.json"
    frozen = json.loads(split_file.read_text())
    assert len(frozen["test_indices"]) == frozen["n_test"]
    b = json.loads(_run(root, spec, out).read_text())  # same seed: verifies, does not overwrite
    for ra, rb in zip(a["results"], b["results"]):
        assert ra["summary"]["pr_auc"] == rb["summary"]["pr_auc"]


def test_changed_data_with_frozen_split_is_refused(pima_root, tmp_path):
    root, spec = pima_root
    out = tmp_path / "results"
    _run(root, spec, out)
    split_file = out / spec.id / "split_seed11.json"
    record = json.loads(split_file.read_text())
    record["dataset_sha256"] = "f" * 64
    split_file.write_text(json.dumps(record))
    with pytest.raises(RuntimeError, match="Refusing"):
        _run(root, spec, out)


def test_group_aware_run_on_duplicated_data(early_root, tmp_path):
    root, spec = early_root
    report = json.loads(_run(root, spec, tmp_path / "r", models=("dummy", "tree")).read_text())
    assert report["split"]["group_duplicates"] is True
    assert report["dataset"]["dev_distinct_groups"] < report["dataset"]["dev_rows"]


@pytest.mark.parametrize("large", [False, True])
def test_every_family_runs_end_to_end(pima_root, tmp_path, large, monkeypatch):
    root, spec = pima_root
    families = get_families(large)
    assert tuple(families) == MODEL_ORDER
    # Shrink grids to one point each to keep the test fast.
    small = {n: f.__class__(f.name, f.role, f.build, {k: v[:1] for k, v in f.grid.items()})
             for n, f in families.items()}
    monkeypatch.setattr(benchmark, "get_families", lambda large_: small)
    cfg = CVConfig(outer_splits=2, outer_repeats=1, inner_splits=2, large=large)
    path = run_dataset(spec.id, root, tmp_path / "r", MODEL_ORDER, seed=5, n_jobs=1, spec=spec, cfg=cfg)
    report = json.loads(path.read_text())
    by_model = {r["model"]: r["summary"] for r in report["results"]}
    assert set(by_model) == set(MODEL_ORDER)
    assert by_model["svm"]["brier"] is None  # no probabilities from SVM
    assert all(np.isfinite(s["roc_auc"]["mean"]) for s in by_model.values())


def test_cli_rejects_missing_data(tmp_path, capsys):
    code = benchmark.main(["--dataset", "pima", "--data-root", str(tmp_path), "--out", str(tmp_path / "o")])
    assert code == 2 and "DATASET_REGISTRY" in capsys.readouterr().err
