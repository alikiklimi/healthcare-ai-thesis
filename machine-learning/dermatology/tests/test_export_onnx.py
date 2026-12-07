"""ONNX export of the final model (WP8) on synthetic images and a tiny random-start refit only."""
import hashlib
import json
from dataclasses import replace

import numpy as np
import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("onnxruntime")
pytest.importorskip("onnxscript")
from PIL import Image  # noqa: E402

from derm_ml import export_onnx, holdout  # noqa: E402
from derm_ml.data import CLASSES  # noqa: E402
from derm_ml.splits import build_record, freeze_split  # noqa: E402
from derm_ml.train import TrainConfig, make_transforms, run  # noqa: E402

from test_splits import synthetic_meta  # noqa: E402

PROTO = holdout.HoldoutProtocol(model="resnet18", lr=3e-3, epochs=1, seed=20261201, image_size=224, pretrained=False)


@pytest.fixture(scope="module")
def backend():
    return export_onnx.load_backend_module()


@pytest.mark.parametrize("size", [(600, 450), (450, 600), (333, 257), (224, 224), (40, 300)])
def test_backend_preprocessing_equals_the_training_evaluation_transform(backend, tmp_path, size):
    rng = np.random.default_rng(sum(size))
    path = tmp_path / "x.png"
    Image.fromarray(rng.integers(0, 256, (size[1], size[0], 3), dtype=np.uint8)).save(path)
    with Image.open(path) as im:
        expected = make_transforms(224)[1](im.convert("RGB")).numpy()
    np.testing.assert_allclose(backend.preprocess(path.read_bytes())[0], expected, atol=1e-6)


@pytest.fixture(scope="module")
def refit(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("export")
    rng = np.random.default_rng(1)
    meta = synthetic_meta(n_lesions=14, seed=3)
    data = tmp / "data"
    (data / "images").mkdir(parents=True)
    for i, dx in zip(meta["image_id"], meta["dx"]):
        base = np.full((60, 80, 3), 35 * CLASSES.index(dx), dtype=np.uint8)
        Image.fromarray(base + rng.integers(0, 30, base.shape, dtype=np.uint8)).save(data / "images" / f"{i}.jpg")
    split, _ = freeze_split(build_record(meta, "synthetic", seed=0), tmp / "results")
    cfg = TrainConfig(model="resnet18", fold=None, lr=PROTO.lr, epochs=PROTO.epochs, seed=PROTO.seed, batch_size=16,
                      image_size=PROTO.image_size, num_workers=0, threads=1, pretrained=False)
    record = run(cfg, data_root=data, results_dir=tmp / "results", runs_dir=tmp / "runs", split_file=split,
                 meta=meta, metadata_sha="synthetic", log=lambda s: None)
    return tmp, data, record


def _export(refit, protocol=PROTO):
    tmp, data, record = refit
    return export_onnx.export(record, data_root=data, runs_dir=tmp / "runs", results_dir=tmp / "out",
                              protocol=protocol, require_clean=False, n_check=8)


def test_export_matches_pytorch_and_writes_a_manifest(refit):
    tmp, _, record = refit
    manifest = json.loads(_export(refit).read_text())
    rec = json.loads(record.read_text())
    onnx_file = tmp / "runs" / rec["run_id"] / "model.onnx"
    assert manifest["onnx_sha256"] == hashlib.sha256(onnx_file.read_bytes()).hexdigest()
    assert manifest["refit_run_id"] == rec["run_id"] and manifest["refit_weights_sha256"] == rec["weights_sha256"]
    assert manifest["classes"] == list(CLASSES)
    p = manifest["parity"]
    assert p["n_images"] == 8 and p["argmax_agreement"] == 1.0 and p["max_abs_prob_diff"] <= 1e-4
    assert "development" in p["images"] and "test" not in p["images"]


def test_export_refuses_a_refit_that_is_not_the_protocol(refit):
    with pytest.raises(holdout.HoldoutError, match="epochs"):
        _export(refit, protocol=replace(PROTO, epochs=11))


def test_export_refuses_an_image_size_the_backend_does_not_use(refit):
    with pytest.raises(export_onnx.ExportError, match="224"):
        _export(refit, protocol=replace(PROTO, image_size=32))
