"""Dermatology ONNX inference (WP8). A tiny ONNX graph is built in each test (random weights, no
training, no dataset image); the real research model is never needed or loaded here."""
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

onnx = pytest.importorskip("onnx")
from onnx import TensorProto, helper, numpy_helper  # noqa: E402

from app.core.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402
from app.services import dermatology_model as svc  # noqa: E402
from app.services import dermatology_onnx as dx  # noqa: E402

URL = "/api/v1/dermatology/analyze"
MANIFEST = Path(__file__).resolve().parents[2] / "machine-learning/dermatology/results/ham10000/onnx_export.json"


def _tiny_model(path: Path, n_classes: int = 7, seed: int = 0) -> str:
    """image (N,3,224,224) → channel means → linear → logits (N, n_classes). Returns its SHA-256."""
    rng = np.random.default_rng(seed)
    w = numpy_helper.from_array(rng.normal(size=(3, n_classes)).astype(np.float32), "w")
    b = numpy_helper.from_array(rng.normal(size=(n_classes,)).astype(np.float32), "b")
    graph = helper.make_graph(
        [helper.make_node("ReduceMean", ["image"], ["m"], axes=[2, 3], keepdims=0),
         helper.make_node("MatMul", ["m", "w"], ["mw"]),
         helper.make_node("Add", ["mw", "b"], ["logits"])],
        "tiny",
        [helper.make_tensor_value_info("image", TensorProto.FLOAT, ["N", 3, 224, 224])],
        [helper.make_tensor_value_info("logits", TensorProto.FLOAT, ["N", n_classes])],
        initializer=[w, b],
    )
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)])
    model.ir_version = 8
    path.write_bytes(model.SerializeToString())
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _image_bytes(size=(600, 450), color=(180, 120, 90), fmt="JPEG") -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, color).save(buffer, format=fmt)
    return buffer.getvalue()


@pytest.fixture(autouse=True)
def _fresh_cache():
    dx.load_classifier.cache_clear()
    yield
    dx.load_classifier.cache_clear()


# ── Preprocessing (identical to the training evaluation transform; parity with torchvision is
#    checked in machine-learning/dermatology/tests/test_export_onnx.py) ──────────────────────────

def test_preprocess_gives_a_normalised_224_tensor():
    x = dx.preprocess(_image_bytes(fmt="PNG"))  # PNG: lossless, so the colour is exact
    assert x.shape == (1, 3, 224, 224) and x.dtype == np.float32
    expected = (np.array([180, 120, 90]) / 255 - np.array(dx.MEAN)) / np.array(dx.STD)
    np.testing.assert_allclose(x[0].mean(axis=(1, 2)), expected, atol=1e-5)


@pytest.mark.parametrize("size", [(600, 450), (450, 600), (224, 224), (64, 48), (4096, 33)])
def test_preprocess_accepts_any_validated_size(size):
    assert dx.preprocess(_image_bytes(size, fmt="PNG")).shape == (1, 3, 224, 224)


def test_preprocess_drops_alpha_like_training():
    buffer = io.BytesIO()
    Image.new("RGBA", (300, 300), (180, 120, 90, 10)).save(buffer, format="PNG")
    np.testing.assert_allclose(dx.preprocess(buffer.getvalue()), dx.preprocess(_image_bytes((300, 300), fmt="PNG")))


# ── Loading: only the pinned file ────────────────────────────────────────────

def test_missing_file_means_no_model(tmp_path):
    assert dx.load_classifier(tmp_path / "absent.onnx", "0" * 64) is None


def test_a_file_with_another_hash_is_refused(tmp_path):
    _tiny_model(tmp_path / "m.onnx")
    with pytest.raises(dx.ModelMismatch, match="SHA-256"):
        dx.load_classifier(tmp_path / "m.onnx", "0" * 64)


def test_a_model_with_the_wrong_number_of_classes_is_refused(tmp_path):
    sha = _tiny_model(tmp_path / "m.onnx", n_classes=5)
    with pytest.raises(dx.ModelMismatch, match="7"):
        dx.load_classifier(tmp_path / "m.onnx", sha)


def test_scores_are_a_softmax_over_the_seven_classes(tmp_path):
    sha = _tiny_model(tmp_path / "m.onnx")
    p = dx.load_classifier(tmp_path / "m.onnx", sha).predict(dx.preprocess(_image_bytes()))
    assert p.shape == (7,) and np.all(p >= 0) and p.sum() == pytest.approx(1.0, abs=1e-6)


def test_pinned_hash_matches_the_committed_export_manifest():
    if not MANIFEST.exists():
        pytest.skip("no ONNX export manifest committed")
    m = json.loads(MANIFEST.read_text())
    assert dx.MODEL_SHA256 == m["onnx_sha256"] and dx.MODEL_VERSION == m["refit_run_id"]
    assert tuple(m["classes"]) == svc.CLASSES
    assert m["preprocessing"] == {"resize": dx.RESIZE, "crop": dx.IMAGE_SIZE, "mean": list(dx.MEAN),
                                  "std": list(dx.STD)}


# ── API ──────────────────────────────────────────────────────────────────────

def _client(tmp_path, sha=None, model=True):
    path = tmp_path / "m.onnx"
    real_sha = _tiny_model(path) if model else None
    settings = Settings(_env_file=None, environment="test", dermatology_model_path=path,
                        dermatology_model_sha256=sha or real_sha or "0" * 64)
    return TestClient(create_app(settings))


def test_api_returns_a_class_and_seven_scores_when_the_model_is_present(tmp_path):
    r = _client(tmp_path).post(URL, content=_image_bytes(), headers={"Content-Type": "image/jpeg"})
    assert r.status_code == 200
    body = r.json()
    assert body["model"]["is_placeholder"] is False and body["model"]["version"] == dx.MODEL_VERSION
    scores = body["class_scores"]
    assert [s["label"] for s in scores] == list(svc.CLASSES)
    assert sum(s["score"] for s in scores) == pytest.approx(1.0, abs=1e-3)
    assert body["predicted_class"] == max(scores, key=lambda s: s["score"])["label"]
    assert body["message"] == svc.MODEL_MESSAGE and body["image_retained"] is False
    assert "not a diagnosis" in body["disclaimer"].lower()


def test_api_keeps_the_placeholder_when_no_model_file_exists(tmp_path):
    r = _client(tmp_path, model=False).post(URL, content=_image_bytes(), headers={"Content-Type": "image/jpeg"})
    assert r.status_code == 200
    assert r.json()["model"]["is_placeholder"] is True and r.json()["class_scores"] == []


def test_api_refuses_a_model_file_that_does_not_match(tmp_path):
    r = _client(tmp_path, sha="0" * 64).post(URL, content=_image_bytes(), headers={"Content-Type": "image/jpeg"})
    assert r.status_code == 503
    assert "does not match" in r.json()["detail"]


def test_invalid_images_are_still_rejected_before_inference(tmp_path):
    r = _client(tmp_path).post(URL, content=b"not an image", headers={"Content-Type": "image/png"})
    assert r.status_code == 422
