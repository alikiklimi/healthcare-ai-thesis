"""Grad-CAM for the final ResNet-18 (decision #41).

Grad-CAM (Selvaraju et al., 2017) weights the last convolutional block's feature maps by the mean
gradient of one class score and keeps the positive part. It shows WHERE in the image the evidence
for that class score is located, at the block's coarse resolution (7×7 for 224 px). It does not show
WHY, does not validate the prediction, and can highlight artefacts (rulers, hair, vignetting).

Selection rule, fixed before the hold-out evaluation: the first ``PER_CLASS`` test images of each
class, ordered by public image id (21 images). Maps are for the predicted class. Grad-CAM runs only
after the one-time hold-out record exists, so these images are never looked at before scoring.

Outputs go to the git-ignored ``runs/gradcam/``: side-by-side PNGs (image | overlay) and
``summary.json`` (image id, true class, predicted class, its score). The PNGs show dataset images
(CC BY-NC 4.0); none is committed without Alice's approval. Research prototype; not a diagnosis.

CLI (from machine-learning/dermatology):
  PYTHONPATH=src python -m derm_ml.gradcam --refit results/ham10000/runs/<refit>.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from PIL import Image
from torch import nn
from torch.nn import functional as F
from torchvision import transforms

from .data import CLASSES, DEFAULT_DATA_ROOT
from .holdout import IMAGES_DIR, PROTOCOL, RECORD_NAME, check_refit, load_test_set
from .models import build_model
from .splits import DEFAULT_RESULTS
from .train import DEFAULT_RUNS, IMAGENET_MEAN, IMAGENET_STD

PER_CLASS = 3


class GradCamError(RuntimeError):
    """Grad-CAM cannot run as declared."""


def grad_cam(model: nn.Module, x: torch.Tensor, target: int, layer: nn.Module | None = None) -> np.ndarray:
    """Heatmap (H, W) in [0, 1] for class ``target`` of a single image ``x`` (1, 3, H, W)."""
    layer = layer if layer is not None else model.layer4
    store: dict[str, torch.Tensor] = {}

    def keep(_module, _inputs, output):
        store["act"] = output
        output.register_hook(lambda g: store.__setitem__("grad", g))

    handle = layer.register_forward_hook(keep)
    try:
        model.eval()
        model.zero_grad(set_to_none=True)
        with torch.enable_grad():
            score = model(x)[0, target]
            score.backward()
    finally:
        handle.remove()
    weights = store["grad"].mean(dim=(2, 3), keepdim=True)
    cam = F.relu((weights * store["act"]).sum(dim=1, keepdim=True))
    cam = F.interpolate(cam, size=x.shape[-2:], mode="bilinear", align_corners=False)[0, 0].detach().numpy()
    model.zero_grad(set_to_none=True)
    peak = cam.max()
    return cam / peak if peak > 0 else cam


def select_images(df: pd.DataFrame, per_class: int = PER_CLASS) -> list[str]:
    """First ``per_class`` image ids of each class (classes in CLASSES order, ids sorted)."""
    return [i for c in CLASSES for i in sorted(df.loc[df["dx"] == c, "image_id"])[:per_class]]


def overlay(rgb: np.ndarray, cam: np.ndarray, alpha: float = 0.45) -> np.ndarray:
    """Blend a blue→red heatmap onto an RGB uint8 image."""
    c = np.clip(cam, 0, 1)[..., None]
    heat = np.concatenate([np.clip(1.5 - np.abs(4 * c - k), 0, 1) for k in (3, 2, 1)], axis=-1)  # r, g, b
    return np.clip((1 - alpha) * rgb + alpha * 255 * heat, 0, 255).astype(np.uint8)


def run(refit_record: Path, holdout_record: Path | None = None, data_root: Path = DEFAULT_DATA_ROOT,
        out_dir: Path = DEFAULT_RUNS / "gradcam", runs_dir: Path = DEFAULT_RUNS, per_class: int = PER_CLASS) -> Path:
    holdout_record = holdout_record or DEFAULT_RESULTS / "ham10000" / f"{RECORD_NAME}.json"
    if not Path(holdout_record).is_file():
        raise GradCamError("the one-time hold-out evaluation has not run yet; Grad-CAM runs after it")
    refit = check_refit(refit_record, runs_dir, PROTOCOL)
    df, _, _ = load_test_set(data_root)
    chosen = select_images(df, per_class)

    model, _ = build_model(PROTOCOL.model, len(CLASSES), pretrained=False)
    model.load_state_dict(torch.load(Path(runs_dir) / refit["run_id"] / "model.pt", map_location="cpu",
                                     weights_only=True))
    size = PROTOCOL.image_size
    crop = transforms.Compose([transforms.Resize(int(round(size / 0.875))), transforms.CenterCrop(size)])
    to_input = transforms.Compose([transforms.ToTensor(), transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD)])
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    truth = dict(zip(df["image_id"], df["dx"]))
    summary = []
    for image_id in chosen:
        with Image.open(Path(data_root) / IMAGES_DIR / f"{image_id}.jpg") as im:
            shown = crop(im.convert("RGB"))
        x = to_input(shown)[None]
        with torch.inference_mode():
            proba = torch.softmax(model(x), dim=1)[0].numpy()
        pred = int(proba.argmax())
        cam = grad_cam(model, x, pred)
        rgb = np.asarray(shown)
        Image.fromarray(np.concatenate([rgb, overlay(rgb, cam)], axis=1)).save(out_dir / f"{image_id}.png")
        summary.append({"image_id": image_id, "true": truth[image_id], "predicted": CLASSES[pred],
                        "score": round(float(proba[pred]), 4)})
    path = out_dir / "summary.json"
    path.write_text(json.dumps({"refit": refit["run_id"], "rule": f"first {per_class} test images per class by id; "
                                "map for the predicted class", "images": summary}, indent=1) + "\n")
    return path


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Grad-CAM for the final ResNet-18 on pre-selected test images.")
    p.add_argument("--refit", type=Path, required=True)
    p.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    a = p.parse_args(argv)
    try:
        out = run(a.refit, data_root=a.data_root)
    except GradCamError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
