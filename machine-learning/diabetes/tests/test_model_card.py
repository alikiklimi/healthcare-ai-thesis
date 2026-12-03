"""WP3 model cards, built from synthetic records only."""
import json

import pytest

from diabetes_ml import descriptive, explain, model_card
from diabetes_ml.benchmark import CVConfig, run_dataset as run_cv
from diabetes_ml.final_eval import run_dataset as run_final
from diabetes_ml.model_card import ModelCardError, build_card, load_records, write_card

FAST = CVConfig(outer_splits=3, outer_repeats=1, inner_splits=2)
GEN = {"commit": "abc1234567", "dirty": False, "created_utc": "2026-12-03T00:00:00+00:00"}


@pytest.fixture
def records_done(pima_root, tmp_path):
    """Every record a card needs, produced by the real pipeline on synthetic data."""
    root, spec = pima_root
    out = tmp_path / "results"
    models = ("dummy", "logreg", "tree")
    cv = run_cv(spec.id, data_root=root, out_dir=out, models=models, seed=11, n_jobs=1, spec=spec, cfg=FAST)
    run_final(spec.id, data_root=root, out_dir=out, models=models, seed=11, n_jobs=1, n_boot=50, spec=spec,
              cfg=FAST, cv_record=json.loads(cv.read_text())["run_id"], require_clean=False, log=lambda s: None)
    explain.run_dataset(spec.id, data_root=root, out_dir=out, seed=11, spec=spec, large=False, require_clean=False,
                        n_explain=20, n_background=10, n_perm=2, log=lambda s: None)
    descriptive.run_dataset(spec.id, data_root=root, out_dir=out, seed=11, spec=spec)
    return root, spec, out


def test_card_is_built_from_records_without_the_data(records_done):
    root, spec, out = records_done
    (root / spec.relative_path).unlink()  # the card must not need the dataset
    path = write_card(spec.id, out, seed=11, spec=spec)
    card = path.read_text()
    final = json.loads((out / spec.id / "final_test_seed11.json").read_text())
    sel = final["cv_selected"]["model"]
    pr = next(r for r in final["results"] if r["model"] == sel)["policies"]["default"]["metrics"]["pr_auc"]
    assert card.startswith(f"# Model card: pima — {sel}")
    assert f"{pr['point']:.3f} [{pr['lo']:.3f}, {pr['hi']:.3f}]" in card  # numbers come from the D5 record
    assert "Experiment 0" in card and "**not evaluated**" in card and "doi:10.1145/3287560.3287596" in card
    for heading in ("1. Model details", "2. Intended use", "4. Test performance", "5. What the model relies on",
                    "6. Factors and subgroups", "8. Provenance"):
        assert f"## {heading}" in card


def test_refuses_missing_or_mismatched_records(records_done):
    _, spec, out = records_done
    shap_path = out / spec.id / "shap_dev_seed11.json"
    rec = json.loads(shap_path.read_text())
    shap_path.write_text(json.dumps(rec | {"d5_record": "another-run"}))
    with pytest.raises(ModelCardError, match="another D5 record"):
        load_records(out, spec.id, 11)
    shap_path.unlink()
    with pytest.raises(ModelCardError, match="Explanation record"):
        load_records(out, spec.id, 11)


def test_flags_a_recall_threshold_that_did_not_transfer(records_done):
    _, spec, out = records_done
    records = load_records(out, spec.id, 11)
    sel = records["final"]["cv_selected"]["model"]
    res = next(r for r in records["final"]["results"] if r["model"] == sel)
    res["policies"]["recall_0.80"]["metrics"]["recall"]["point"] = 0.62
    assert "did not transfer" in build_card(spec, records, GEN)
    res["policies"]["recall_0.80"]["metrics"]["recall"]["point"] = 0.79
    assert "did not transfer" not in build_card(spec, records, GEN)


def test_missing_values_print_as_not_available():
    assert model_card._ci({"point": None}) == "n/a"
    assert model_card._ci({"point": 0.5, "lo": None, "hi": None}) == "0.500 (CI n/a)"
