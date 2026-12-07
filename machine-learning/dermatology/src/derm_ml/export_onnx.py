"""Export the final ResNet-18 (decision #41) to ONNX for the backend (WP8).

1. Check the refit exactly as the hold-out evaluation did (settings, clean code, weights SHA-256),
   and that its image size is the one the backend preprocesses to.
2. Export to ``runs/<refit>/model.onnx`` (git-ignored, one file, batch size 1).
3. Parity: score the first ``n_check`` development images (by image id; never a test image) with
   PyTorch + the training evaluation transform, and with the backend's own code
   (``backend/app/services/dermatology_onnx.py``: its preprocessing and onnxruntime). Refuse unless
   every predicted class agrees and the largest probability difference is at most ``TOLERANCE``.
4. Write ``results/ham10000/onnx_export.json`` (committed): hashes, parity, versions. The backend
   pins ``onnx_sha256`` and refuses any other file.

CLI (from machine-learning/dermatology):
  PYTHONPATH=src python -m derm_ml.export_onnx --refit results/ham10000/runs/<refit>.json
then copy the ONNX file to backend/models/dermatology_resnet18.onnx (git-ignored).
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch

from .data import CLASSES, DEFAULT_DATA_ROOT
from .holdout import PROTOCOL, HoldoutError, HoldoutProtocol, check_refit
from .models import build_model
from .splits import DEFAULT_RESULTS
from .train import DEFAULT_RUNS, REPO_ROOT, git_state, make_transforms

BACKEND_MODULE = REPO_ROOT / "backend" / "app" / "services" / "dermatology_onnx.py"
MANIFEST_NAME = "onnx_export.json"
TOLERANCE = 1e-4
N_CHECK = 64


class ExportError(RuntimeError):
    """The export cannot be produced or does not match PyTorch."""


def load_backend_module(path: Path = BACKEND_MODULE):
    """The backend's inference module, loaded from its file (repository code; needs numpy, Pillow, onnxruntime)."""
    spec = importlib.util.spec_from_file_location("backend_dermatology_onnx", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _versions() -> dict:
    import onnx
    import onnxruntime
    import onnxscript
    import torchvision
    return {"torch": torch.__version__, "torchvision": torchvision.__version__, "onnx": onnx.__version__,
            "onnxscript": onnxscript.__version__, "onnxruntime": onnxruntime.__version__}


def export(refit_record: Path, data_root: Path = DEFAULT_DATA_ROOT, runs_dir: Path = DEFAULT_RUNS,
           results_dir: Path = DEFAULT_RESULTS / "ham10000", protocol: HoldoutProtocol = PROTOCOL,
           require_clean: bool = True, n_check: int = N_CHECK, log=print) -> Path:
    backend = load_backend_module()
    if protocol.image_size != backend.IMAGE_SIZE:
        raise ExportError(f"the backend preprocesses to {backend.IMAGE_SIZE} px; the protocol uses "
                          f"{protocol.image_size} px")
    git = git_state()
    if require_clean and git["dirty"] is not False:
        raise ExportError("code is not committed (or git is unavailable); commit before exporting")
    refit = check_refit(refit_record, runs_dir, protocol, require_clean)
    if tuple(refit["classes"]) != CLASSES:
        raise ExportError("class order differs from the training package")

    model, _ = build_model(protocol.model, len(CLASSES), pretrained=False)
    run_dir = Path(runs_dir) / refit["run_id"]
    model.load_state_dict(torch.load(run_dir / "model.pt", map_location="cpu", weights_only=True))
    model.eval()
    onnx_path = run_dir / "model.onnx"
    dummy = torch.zeros(1, 3, protocol.image_size, protocol.image_size)
    torch.onnx.export(model, (dummy,), onnx_path, input_names=["image"], output_names=["logits"],
                      dynamo=True, external_data=False)
    onnx_bytes = onnx_path.read_bytes()
    classifier = backend.OnnxClassifier(onnx_bytes)

    images = sorted(Path(data_root, "images").glob("*.jpg"))[:n_check]
    if len(images) < n_check:
        raise ExportError(f"need {n_check} development images, found {len(images)}")
    evaluate = make_transforms(protocol.image_size)[1]
    from PIL import Image
    worst, agree = 0.0, 0
    for path in images:
        with Image.open(path) as im:
            x = evaluate(im.convert("RGB"))[None]
        with torch.inference_mode():
            p_torch = torch.softmax(model(x), dim=1)[0].double().numpy()
        p_onnx = classifier.predict(backend.preprocess(path.read_bytes()))
        worst = max(worst, float(np.abs(p_torch - p_onnx).max()))
        agree += int(p_torch.argmax() == p_onnx.argmax())
    log(f"parity on {len(images)} development images: max |Δp| = {worst:.2e}, arg-max agreement {agree}/{len(images)}")
    if worst > TOLERANCE or agree != len(images):
        raise ExportError(f"ONNX does not match PyTorch (max |Δp| {worst:.2e}, agreement {agree}/{len(images)})")

    manifest = {
        "refit_run_id": refit["run_id"],
        "refit_weights_sha256": refit["weights_sha256"],
        "onnx_file": f"runs/{refit['run_id']}/model.onnx (git-ignored; install as backend/models/dermatology_resnet18.onnx)",
        "onnx_sha256": hashlib.sha256(onnx_bytes).hexdigest(),
        "input": {"name": "image", "shape": [1, 3, protocol.image_size, protocol.image_size], "dtype": "float32"},
        "output": {"name": "logits", "shape": [1, len(CLASSES)], "softmax": "applied by the backend"},
        "classes": list(CLASSES),
        "preprocessing": {"resize": backend.RESIZE, "crop": backend.IMAGE_SIZE, "mean": list(backend.MEAN),
                          "std": list(backend.STD)},
        "parity": {"images": f"first {len(images)} development images by image id", "n_images": len(images),
                   "max_abs_prob_diff": worst, "argmax_agreement": agree / len(images), "tolerance": TOLERANCE,
                   "compared": "PyTorch + training evaluation transform vs backend preprocessing + onnxruntime"},
        "versions": _versions(),
        "provenance": {"git": git, "created_utc": datetime.now(timezone.utc).isoformat()},
        "note": "Deployment copy of the decision #41 model for the local research demo. No new evaluation: "
                "the test results are in holdout_isic2018.json. Research prototype; not a diagnosis.",
    }
    out = Path(results_dir) / MANIFEST_NAME
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=1) + "\n")
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Export the final dermatology model to ONNX and check parity.")
    p.add_argument("--refit", type=Path, required=True)
    p.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    a = p.parse_args(argv)
    try:
        out = export(a.refit, data_root=a.data_root)
    except (HoldoutError, ExportError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
