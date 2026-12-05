"""Training loop, models and metrics on tiny synthetic images (no real data)."""
import json
from pathlib import Path

import numpy as np
import pytest

torch = pytest.importorskip("torch")
from PIL import Image  # noqa: E402

from derm_ml import models as models_mod  # noqa: E402
from derm_ml import train as train_mod  # noqa: E402
from derm_ml.data import CLASSES  # noqa: E402
from derm_ml.metrics import multiclass_metrics  # noqa: E402
from derm_ml.models import build_model, set_train_mode, trainable_parameters  # noqa: E402
from derm_ml.splits import build_record, freeze_split  # noqa: E402
from derm_ml.train import TrainConfig, class_weights, run  # noqa: E402

from test_splits import synthetic_meta  # noqa: E402


@pytest.fixture
def tiny_data(tmp_path):
    meta = synthetic_meta(n_lesions=60, seed=4)
    img_dir = tmp_path / "data" / "images"
    img_dir.mkdir(parents=True)
    rng = np.random.default_rng(0)
    for i, dx in zip(meta["image_id"], meta["dx"]):
        base = np.full((48, 64, 3), 40 * CLASSES.index(dx), dtype=np.uint8)  # class-dependent colour
        noise = rng.integers(0, 30, base.shape, dtype=np.uint8)
        Image.fromarray(base + noise).save(img_dir / f"{i}.jpg")
    path, _ = freeze_split(build_record(meta, "synthetic", seed=0), tmp_path / "results")
    return meta, tmp_path, path


def cfg(**kw):
    base = dict(model="small_cnn", fold=0, lr=3e-3, epochs=2, patience=5, batch_size=16, image_size=32,
                num_workers=0, threads=1, pretrained=False)
    return TrainConfig(**(base | kw))


def _run(tiny_data, **kw):
    meta, tmp, split = tiny_data
    out = run(cfg(**kw), data_root=tmp / "data", results_dir=tmp / "results", runs_dir=tmp / "runs",
              split_file=split, meta=meta, metadata_sha="synthetic", log=lambda s: None)
    return json.loads(out.read_text()), tmp


def test_fold_run_writes_record_predictions_and_ignored_weights(tiny_data):
    rec, tmp = _run(tiny_data)
    meta, _, split = tiny_data
    folds = json.loads(split.read_text())["assignments"]
    val_ids = {i for i, f in folds.items() if f == 0}
    assert set(rec["val_predictions"]) == val_ids  # exactly the validation fold
    assert rec["n_train"] + rec["n_val"] == len(meta)
    assert all(abs(sum(p) - 1) < 1e-3 for p in rec["val_predictions"].values())
    assert rec["best_epoch"] in (1, 2) and len(rec["history"]) == 2
    assert rec["val_metrics"]["balanced_accuracy"] >= 0
    assert rec["provenance"]["split_fingerprint"] == json.loads(split.read_text())["fingerprint"]
    assert (tmp / "runs" / rec["run_id"] / "model.pt").exists()


def test_training_is_deterministic(tiny_data):
    a, _ = _run(tiny_data)
    b, _ = _run(tiny_data)
    assert [h["train_loss"] for h in a["history"]] == pytest.approx([h["train_loss"] for h in b["history"]])
    assert a["val_predictions"] == b["val_predictions"]


def test_early_stopping_stops_after_patience(tiny_data):
    rec, _ = _run(tiny_data, epochs=8, patience=1, lr=0.0)  # lr 0: no improvement after epoch 1
    assert len(rec["history"]) == 2 and rec["best_epoch"] == 1


def test_refit_mode_uses_all_images_and_no_validation(tiny_data):
    rec, _ = _run(tiny_data, fold=None, epochs=1)
    assert rec["n_val"] == 0 and rec["val_metrics"] is None and rec["n_train"] == len(tiny_data[0])


def test_class_weights_come_from_training_labels_only(tiny_data, monkeypatch):
    seen = []
    real = train_mod.class_weights
    monkeypatch.setattr(train_mod, "class_weights", lambda y, n: seen.append(len(y)) or real(y, n))
    rec, _ = _run(tiny_data, epochs=1)
    assert seen == [rec["n_train"]]


def test_class_weights_inverse_frequency():
    w = class_weights(np.array([0, 0, 0, 1]), 3).numpy()
    assert w[1] == pytest.approx(3 * w[0]) and w[2] == 0
    assert w[:2].mean() == pytest.approx(1.0)


def test_frozen_resnet_trains_only_the_head():
    model, _ = build_model("resnet18_frozen", 7, pretrained=False)
    params = trainable_parameters(model)
    assert sum(p.numel() for p in params) == 512 * 7 + 7
    set_train_mode(model, "resnet18_frozen")
    assert not model.bn1.training and model.fc.training


def test_pretrained_weights_are_hash_checked_and_safely_loaded(monkeypatch):
    calls = {}
    reference = build_model("resnet18", 1000, pretrained=False)[0].state_dict()

    def fake_load(url, **kw):
        calls.update(kw, url=url)
        return reference

    monkeypatch.setattr(models_mod, "load_state_dict_from_url", fake_load)
    model, info = build_model("resnet18", 7, pretrained=True)
    assert calls["check_hash"] is True and calls["weights_only"] is True
    assert calls["url"].startswith("https://download.pytorch.org/models/")
    assert info["pretrained"] == calls["url"] and model.fc.out_features == 7


def test_metrics_balanced_accuracy_and_absent_classes():
    y = np.array([0, 0, 1, 1, 5, 5])
    proba = np.eye(7)[[0, 0, 1, 5, 5, 5]] * 0.9 + 0.1 / 7
    m = multiclass_metrics(y, proba)
    assert m["balanced_accuracy"] == pytest.approx((1 + 0.5 + 1) / 3)
    assert m["recall"]["vasc"] == 0 and m["support"]["vasc"] == 0
    assert m["macro_auroc_ovr"] is not None


def test_train_module_never_references_the_holdout():
    src = Path(train_mod.__file__).read_text()
    code = src.split('"""', 2)[2]  # ignore the module docstring, which explains the rule
    assert "isic2018" not in code.lower() and "test_images" not in code.lower()


def test_git_state_flags_untracked_package_code(monkeypatch):
    outputs = {"--untracked-files=no": "", "--untracked-files=all": "?? machine-learning/dermatology/src/derm_ml/new.py"}

    class R:
        def __init__(self, out):
            self.stdout = out

    def fake_run(cmd, **kw):
        if cmd[1] == "rev-parse":
            return R("abc")
        return R(next(v for k, v in outputs.items() if k in cmd))

    monkeypatch.setattr(train_mod.subprocess, "run", fake_run)
    assert train_mod.git_state() == {"commit": "abc", "dirty": True}
    outputs["--untracked-files=all"] = ""
    assert train_mod.git_state()["dirty"] is False


def test_record_stores_the_sha256_of_the_saved_weights(tiny_data):
    import hashlib
    rec, tmp = _run(tiny_data, fold=None, epochs=1)
    weights = tmp / "runs" / rec["run_id"] / "model.pt"
    assert rec["weights_sha256"] == hashlib.sha256(weights.read_bytes()).hexdigest()
