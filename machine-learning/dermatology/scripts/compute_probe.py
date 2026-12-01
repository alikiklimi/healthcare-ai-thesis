"""Compute probe: how long would CNN training take on this machine?

Times (1) the image pipeline (JPEG decode + resize + augmentation) and
(2) training steps (forward + backward + optimiser) at 224 px for a small
baseline CNN, ResNet-18 and EfficientNet-B0, plus (3) frozen-backbone feature
extraction (inference only). Uses RANDOM weights: compute cost is identical to
pretrained weights, so nothing is downloaded. Reads development images only
(HAM10000), never the ISIC 2018 test set. No model is saved; no metric is
computed. Outputs timings only.

Usage (from machine-learning/dermatology, venv active):
  PYTHONPATH=src python scripts/compute_probe.py [--out results/compute_probe.json]
"""
from __future__ import annotations

import argparse
import json
import platform
import time
from pathlib import Path

import torch
import torchvision
from PIL import Image
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms

from derm_ml.data import DEFAULT_DATA_ROOT, load_metadata

TRAIN_IMAGES_PER_FOLD = 8012  # 4 of 5 folds of the frozen split
SIZE = 224


class Images(Dataset):
    def __init__(self, paths, transform):
        self.paths, self.transform = paths, transform

    def __len__(self):
        return len(self.paths)

    def __getitem__(self, i):
        with Image.open(self.paths[i]) as im:
            return self.transform(im.convert("RGB")), 0


def small_cnn(n_classes: int = 7) -> nn.Module:
    def block(i, o):
        return nn.Sequential(nn.Conv2d(i, o, 3, padding=1), nn.BatchNorm2d(o), nn.ReLU(), nn.MaxPool2d(2))
    return nn.Sequential(block(3, 32), block(32, 64), block(64, 128), block(128, 256),
                         nn.AdaptiveAvgPool2d(1), nn.Flatten(), nn.Dropout(0.3), nn.Linear(256, n_classes))


def build(name: str) -> nn.Module:
    if name == "small_cnn":
        return small_cnn()
    if name == "resnet18":
        m = models.resnet18(weights=None)
        m.fc = nn.Linear(m.fc.in_features, 7)
        return m
    if name == "efficientnet_b0":
        m = models.efficientnet_b0(weights=None)
        m.classifier[1] = nn.Linear(m.classifier[1].in_features, 7)
        return m
    raise ValueError(name)


def time_pipeline(paths, workers: int, batch: int = 32, n_batches: int = 12) -> float:
    tf = transforms.Compose([
        transforms.RandomResizedCrop(SIZE, scale=(0.6, 1.0)), transforms.RandomHorizontalFlip(),
        transforms.RandomVerticalFlip(), transforms.ColorJitter(0.1, 0.1, 0.1), transforms.ToTensor(),
    ])
    loader = DataLoader(Images(paths[: batch * n_batches], tf), batch_size=batch, num_workers=workers)
    it = iter(loader)
    next(it)  # warm-up (worker start)
    start = time.perf_counter()
    n = 0
    for x, _ in it:
        n += x.shape[0]
    return n / (time.perf_counter() - start)


def time_train(name: str, batch: int = 32, steps: int = 6) -> float:
    torch.manual_seed(0)
    model = build(name).train()
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3)
    loss_fn = nn.CrossEntropyLoss()
    x, y = torch.randn(batch, 3, SIZE, SIZE), torch.randint(0, 7, (batch,))
    for _ in range(2):  # warm-up
        opt.zero_grad(); loss_fn(model(x), y).backward(); opt.step()
    start = time.perf_counter()
    for _ in range(steps):
        opt.zero_grad(); loss_fn(model(x), y).backward(); opt.step()
    return batch * steps / (time.perf_counter() - start)


@torch.inference_mode()
def time_features(name: str, batch: int = 64, steps: int = 4) -> float:
    model = build(name).eval()
    x = torch.randn(batch, 3, SIZE, SIZE)
    model(x)
    start = time.perf_counter()
    for _ in range(steps):
        model(x)
    return batch * steps / (time.perf_counter() - start)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    parser.add_argument("--out", type=Path, default=Path("results/compute_probe.json"))
    args = parser.parse_args()
    meta, _ = load_metadata(args.data_root)
    paths = [args.data_root / "images" / f"{i}.jpg" for i in meta["image_id"].sample(frac=1, random_state=0)]

    report = {"torch": torch.__version__, "torchvision": torchvision.__version__,
              "python": platform.python_version(), "cpu": platform.processor() or platform.machine(),
              "torch_threads": torch.get_num_threads(), "cuda_or_rocm_available": torch.cuda.is_available(),
              "image_size": SIZE, "train_images_per_fold": TRAIN_IMAGES_PER_FOLD,
              "pipeline_images_per_s": {}, "train_images_per_s": {}, "feature_images_per_s": {}}
    for w in (0, 4, 8):
        report["pipeline_images_per_s"][w] = round(time_pipeline(paths, w), 1)
        print("pipeline workers", w, report["pipeline_images_per_s"][w], flush=True)
    for name in ("small_cnn", "resnet18", "efficientnet_b0"):
        report["train_images_per_s"][name] = round(time_train(name), 1)
        report["feature_images_per_s"][name] = round(time_features(name), 1)
        print(name, report["train_images_per_s"][name], report["feature_images_per_s"][name], flush=True)
    report["est_minutes_per_epoch_compute_only"] = {
        k: round(TRAIN_IMAGES_PER_FOLD / v / 60, 1) for k, v in report["train_images_per_s"].items()}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
