"""ONNX inference for the dermatology research model (WP8).

The model is the final ResNet-18 of decision #41, exported to ONNX by machine-learning/dermatology
(`derm_ml.export_onnx`). ONNX is a plain computation graph: loading it cannot execute code, unlike a
pickle. The file is never committed (CC BY-NC training data, and weights are not versioned); a server
uses it only if its SHA-256 equals ``MODEL_SHA256``, the hash recorded in
`machine-learning/dermatology/results/ham10000/onnx_export.json` (a test checks the two agree).

Preprocessing reproduces the training evaluation transform exactly (torchvision Resize(256) on the
shorter side, CenterCrop(224), ToTensor, ImageNet normalisation); the export step checks parity on
development images. Scores are a softmax: model outputs, not calibrated probabilities.
"""
from __future__ import annotations

import hashlib
import io
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

N_CLASSES = 7
IMAGE_SIZE = 224
RESIZE = 256  # round(224 / 0.875), as in training
MEAN = (0.485, 0.456, 0.406)
STD = (0.229, 0.224, 0.225)

# Pinned research model (decision #41): refit run and the SHA-256 of its ONNX export.
MODEL_VERSION = "resnet18-foldall-lr0.0003-20261206T193135Z"
MODEL_SHA256 = "db218a9d0a70175d9b1d9c00a41a46fc388927cc3ff42fc587f3af3dd52c9550"


class ModelMismatch(RuntimeError):
    """A model file is present but is not the pinned research model."""


def preprocess(data: bytes) -> np.ndarray:
    """Validated JPEG/PNG bytes → float32 array (1, 3, 224, 224)."""
    with Image.open(io.BytesIO(data)) as image:
        rgb = image.convert("RGB")
    w, h = rgb.size
    # torchvision Resize(int): the shorter side becomes RESIZE, the longer is truncated proportionally.
    if w <= h:
        size = (RESIZE, int(RESIZE * h / w))
    else:
        size = (int(RESIZE * w / h), RESIZE)
    rgb = rgb.resize(size, Image.Resampling.BILINEAR)
    # torchvision CenterCrop: offsets use Python's round().
    left = int(round((size[0] - IMAGE_SIZE) / 2.0))
    top = int(round((size[1] - IMAGE_SIZE) / 2.0))
    rgb = rgb.crop((left, top, left + IMAGE_SIZE, top + IMAGE_SIZE))
    x = np.asarray(rgb, dtype=np.float32) / 255.0
    x = (x - np.asarray(MEAN, dtype=np.float32)) / np.asarray(STD, dtype=np.float32)
    return np.ascontiguousarray(x.transpose(2, 0, 1)[None])


class OnnxClassifier:
    def __init__(self, model_bytes: bytes) -> None:
        import onnxruntime as ort  # imported here so servers without the model need nothing extra

        options = ort.SessionOptions()
        options.log_severity_level = 3
        self._session = ort.InferenceSession(model_bytes, options, providers=["CPUExecutionProvider"])
        self._input = self._session.get_inputs()[0].name
        out_shape = self._session.get_outputs()[0].shape
        if not out_shape or out_shape[-1] != N_CLASSES:
            raise ModelMismatch(f"the model must output {N_CLASSES} class scores, got shape {out_shape}")

    def predict(self, x: np.ndarray) -> np.ndarray:
        logits = self._session.run(None, {self._input: x})[0][0].astype(np.float64)
        e = np.exp(logits - logits.max())
        return e / e.sum()


@lru_cache(maxsize=2)
def load_classifier(path: Path, expected_sha256: str) -> OnnxClassifier | None:
    """The pinned model, or None if no model file is present. Any other file raises ModelMismatch."""
    path = Path(path)
    if not path.is_file():
        return None
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected_sha256:
        raise ModelMismatch("the model file's SHA-256 does not match the pinned research model")
    return OnnxClassifier(data)
