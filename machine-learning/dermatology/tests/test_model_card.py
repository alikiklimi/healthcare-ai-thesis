"""Dermatology model card (WP7), built from JSON records only: synthetic records, plus a check that the
committed card is up to date with the committed records."""
import copy
import json

import pytest

from derm_ml import model_card
from derm_ml.data import CLASSES

RUN = "resnet18-foldall-lr0.0003-20990101T000000Z"
SHA = "ab" * 32


def _ci(value, lo, hi):
    return {"value": value, "lo": lo, "hi": hi, "n_valid": 2000}


@pytest.fixture
def records():
    k = len(CLASSES)
    cm = [[10 if i == j else (1 if j == (i + 1) % k else 0) for j in range(k)] for i in range(k)]
    cm[5][4] = 25  # the largest off-diagonal cell: true nv predicted as mel
    holdout = {
        "task": "ham10000_7class", "decision": 41, "selection_metric": "balanced_accuracy",
        "protocol": {"model": "resnet18", "lr": 3e-4, "epochs": 11, "seed": 20261201, "image_size": 224,
                     "pretrained": True},
        "refit": {"run_id": RUN, "commit": "c" * 40, "weights_sha256": SHA, "n_train": 10015},
        "labels_sha256": "40" * 32, "n_images": 1511, "n_lesions": 1222, "excluded_images": ["ISIC_0035068"],
        "classes": list(CLASSES),
        "metrics": {
            "balanced_accuracy": _ci(0.77446, 0.73545, 0.81035),
            "macro_f1": _ci(0.70770, 0.66695, 0.74194),
            "macro_auroc_ovr": _ci(0.95968, 0.95153, 0.96711),
            "accuracy": _ci(0.75778, 0.73320, 0.78167),
            "recall": {c: _ci(0.5 + i / 20, 0.4, 0.9) for i, c in enumerate(CLASSES)},
            "precision": {c: _ci(0.9 - i / 20, 0.3, 0.95) for i, c in enumerate(CLASSES)},
            "support": {c: 10 + i for i, c in enumerate(CLASSES)},
            "confusion_matrix": cm,
        },
        "bootstrap": {"n_boot": 2000, "seed": 20261201, "unit": "lesion", "interval": "95% percentile"},
        "scores_file": "holdout_isic2018_scores.csv.gz",
        "provenance": {"git": {"commit": "c" * 40, "dirty": False}, "torch": "2.15.0+cpu"},
        "note": "Same-source external test set ...",
    }
    refit = {
        "run_id": RUN, "task": "ham10000_7class",
        "config": {"model": "resnet18", "fold": None, "lr": 3e-4, "epochs": 11, "batch_size": 32,
                   "weight_decay": 1e-4, "image_size": 224, "seed": 20261201, "pretrained": True},
        "model_info": {"pretrained": "https://download.pytorch.org/models/resnet18-f37072fd.pth",
                       "weights_sha256": "f3" * 32},
        "provenance": {"git": {"commit": "c" * 40, "dirty": False}, "python": "3.14.10", "torch": "2.15.0+cpu",
                       "torchvision": "0.29.2+cpu"},
        "n_train": 10015, "n_val": 0, "weights_file": f"runs/{RUN}/model.pt (git-ignored)", "weights_sha256": SHA,
    }

    def setting(model, mean, sd):
        return {"setting": {"model": model, "lr": 3e-4, "epochs": 15, "patience": 3},
                "metrics": {"balanced_accuracy": {"mean": mean, "sd": sd, "folds": [mean] * 5}},
                "per_class_recall": {c: {"mean": 0.6, "sd": 0.1, "folds": [0.6] * 5} for c in CLASSES},
                "best_epochs": [11, 6, 14, 14, 10]}
    cv = [setting("resnet18", 0.76602, 0.01879), setting("small_cnn", 0.59911, 0.00912),
          setting("resnet18_frozen", 0.56208, 0.02401)]
    return holdout, refit, cv


def test_card_reports_the_recorded_numbers(records):
    card = model_card.build_card(*records)
    assert "| Balanced accuracy (predeclared) | 0.774 [0.735, 0.810] |" in card
    assert "0.708 [0.667, 0.742]" in card and "0.960 [0.952, 0.967]" in card and "0.758 [0.733, 0.782]" in card
    assert "0.766 ± 0.019" in card and "0.599 ± 0.009" in card and "0.562 ± 0.024" in card
    assert RUN in card and SHA in card and "1,511 images of 1,222 lesions" in card and "ISIC_0035068" in card
    for c in CLASSES:  # one per-class row each, with the test support
        assert sum(line.startswith(f"| {c} |") for line in card.splitlines()) == 1


def test_card_names_the_largest_confusion(records):
    assert "nv → mel (25 images)" in model_card.build_card(*records)


def test_low_precision_classes_are_explained_from_the_matrix(records):
    holdout, refit, cv = records
    holdout["metrics"]["precision"]["mel"]["value"] = 0.40  # column mel: 10 right, 1 from df, 25 from nv
    card = model_card.build_card(holdout, refit, cv)
    assert "`mel`: 26 of 36 predictions wrong; largest source `nv` (25)" in card
    assert "`akiec`:" not in card  # precision 0.9 in the fixture: not listed


def test_card_carries_the_required_caveats(records):
    card = model_card.build_card(*records).lower()
    for phrase in ("not a diagnosis", "same-source external test set", "not independent external validation",
                   "evaluated once", "subgroup performance was **not evaluated**", "skin type is not recorded",
                   "grad-cam", "not calibrated", "cc by-nc 4.0"):
        assert phrase in card, phrase


@pytest.mark.parametrize("where, key, value", [
    ("refit", "run_id", "another-run"),
    ("refit", "weights_sha256", "00" * 32),
    ("refit_git", "dirty", True),
    ("holdout_refit", "commit", "d" * 40),
])
def test_inconsistent_records_are_refused(records, where, key, value):
    holdout, refit, cv = copy.deepcopy(records)
    target = {"refit": refit, "refit_git": refit["provenance"]["git"], "holdout_refit": holdout["refit"]}[where]
    target[key] = value
    with pytest.raises(model_card.ModelCardError):
        model_card.build_card(holdout, refit, cv)


def test_card_needs_the_cv_entry_of_the_chosen_model(records):
    holdout, refit, cv = records
    with pytest.raises(model_card.ModelCardError, match="resnet18"):
        model_card.build_card(holdout, refit, [e for e in cv if e["setting"]["model"] != "resnet18"])


def test_load_and_write_round_trip(records, tmp_path):
    holdout, refit, cv = records
    (tmp_path / "runs").mkdir()
    (tmp_path / "holdout_isic2018.json").write_text(json.dumps(holdout))
    (tmp_path / "runs" / f"{RUN}.json").write_text(json.dumps(refit))
    (tmp_path / "cv_summary.json").write_text(json.dumps(cv))
    out = model_card.write_card(tmp_path)
    assert out.name == model_card.CARD_NAME and out.read_text() == model_card.build_card(*records)
    assert model_card.is_up_to_date(tmp_path)
    out.write_text(out.read_text() + "edited\n")
    assert not model_card.is_up_to_date(tmp_path)


def test_committed_card_matches_the_committed_records():
    if not (model_card.RESULTS / "holdout_isic2018.json").exists():
        pytest.skip("no hold-out record committed yet")
    assert model_card.is_up_to_date(model_card.RESULTS), "run: PYTHONPATH=src python -m derm_ml.model_card"
