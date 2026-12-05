"""Train and validate one model on one fold of the frozen HAM10000 split.

Leakage rules (protocol §5, decisions #24, #29):
* Only development images (HAM10000) are used. The ISIC 2018 Task 3 hold-out is
  never read by this module.
* Class weights are computed from the training fold only.
* Early stopping selects the epoch with the best validation balanced accuracy.
  Because the validation fold chooses the epoch, fold scores are slightly
  optimistic; the final model is refit on all development images for a fixed
  number of epochs decided from CV, and the hold-out is scored once.

Outputs: a JSON record in ``results/ham10000/runs/`` (config, provenance, history,
metrics, validation predictions keyed by public image id) and the best weights in
git-ignored ``runs/``. Research prototype only; outputs are not diagnoses.

CLI (from machine-learning/dermatology, venv active):
  PYTHONPATH=src python -m derm_ml.train --model resnet18 --fold 0 --lr 3e-4 --epochs 12
"""
from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torchvision
from PIL import Image
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms

from .data import CLASSES, DEFAULT_DATA_ROOT, load_metadata, sha256
from .metrics import SELECTION_METRIC, multiclass_metrics
from .models import MODEL_NAMES, build_model, set_train_mode, trainable_parameters
from .splits import DEFAULT_RESULTS, SPLIT_SEED, load_split

PACKAGE_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = PACKAGE_ROOT.parents[1]
DEFAULT_RUNS = PACKAGE_ROOT / "runs"  # git-ignored weights
FROZEN_SPLIT = DEFAULT_RESULTS / "ham10000" / f"split_seed{SPLIT_SEED}.json"  # the one frozen split
IMAGENET_MEAN, IMAGENET_STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)


@dataclass
class TrainConfig:
    model: str
    fold: int | None  # None = refit on all development images (no validation, fixed epochs)
    lr: float
    epochs: int
    patience: int = 4
    batch_size: int = 32
    weight_decay: float = 1e-4
    image_size: int = 224
    seed: int = 20261201
    num_workers: int = 4
    threads: int = 8
    max_train_images: int | None = None  # smoke runs only; recorded
    pretrained: bool = True


class HamImages(Dataset):
    def __init__(self, paths: list[Path], labels: np.ndarray, transform):
        self.paths, self.labels, self.transform = paths, labels, transform

    def __len__(self) -> int:
        return len(self.paths)

    def __getitem__(self, i):
        with Image.open(self.paths[i]) as im:
            return self.transform(im.convert("RGB")), int(self.labels[i])


def make_transforms(size: int):
    norm = transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD)
    train = transforms.Compose([
        transforms.RandomResizedCrop(size, scale=(0.6, 1.0)),
        transforms.RandomHorizontalFlip(), transforms.RandomVerticalFlip(),
        transforms.RandomRotation(20),
        transforms.ColorJitter(brightness=0.1, contrast=0.1, saturation=0.1),
        transforms.ToTensor(), norm,
    ])
    evaluate = transforms.Compose([
        transforms.Resize(int(round(size / 0.875))), transforms.CenterCrop(size), transforms.ToTensor(), norm,
    ])
    return train, evaluate


def class_weights(labels: np.ndarray, n_classes: int) -> torch.Tensor:
    """Inverse-frequency weights from the TRAINING labels, normalised to mean 1."""
    counts = np.bincount(labels, minlength=n_classes).astype(float)
    w = np.where(counts > 0, counts.sum() / (n_classes * np.maximum(counts, 1)), 0.0)
    return torch.tensor(w / w[counts > 0].mean(), dtype=torch.float32)


def git_state() -> dict:
    def run(*args):
        try:
            return subprocess.run(["git", *args], cwd=REPO_ROOT, capture_output=True, text=True,
                                  check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return None
    # Dirty = edits to tracked files anywhere, or NEW (untracked) code in this package.
    # New result files are expected and do not count.
    tracked = run("status", "--porcelain", "--untracked-files=no")
    new_code = run("status", "--porcelain", "--untracked-files=all", "--",
                   str(PACKAGE_ROOT / "src"), str(PACKAGE_ROOT / "scripts"))
    dirty = None if tracked is None or new_code is None else bool(tracked or new_code)
    return {"commit": run("rev-parse", "HEAD"), "dirty": dirty}


@torch.inference_mode()
def predict(model: nn.Module, loader: DataLoader) -> tuple[np.ndarray, np.ndarray]:
    model.eval()
    probs, ys = [], []
    for x, y in loader:
        probs.append(torch.softmax(model(x), dim=1).numpy())
        ys.append(y.numpy())
    return np.concatenate(probs), np.concatenate(ys)


def run(cfg: TrainConfig, data_root: Path = DEFAULT_DATA_ROOT, results_dir: Path = DEFAULT_RESULTS,
        runs_dir: Path = DEFAULT_RUNS, split_file: Path | None = None, meta: pd.DataFrame | None = None,
        metadata_sha: str | None = None, log=print) -> Path:
    if cfg.model not in MODEL_NAMES:
        raise ValueError(f"Unknown model {cfg.model}")
    torch.manual_seed(cfg.seed)
    np.random.seed(cfg.seed)
    torch.set_num_threads(cfg.threads)
    if meta is None:
        meta, metadata_sha = load_metadata(data_root)
    split_file = split_file or FROZEN_SPLIT
    folds = load_split(meta, split_file).to_numpy()
    split_fp = json.loads(Path(split_file).read_text())["fingerprint"]
    labels = meta["dx"].map({c: i for i, c in enumerate(CLASSES)}).to_numpy()
    paths = [Path(data_root) / "images" / f"{i}.jpg" for i in meta["image_id"]]

    if cfg.fold is None:
        train_idx, val_idx = np.arange(len(meta)), np.array([], dtype=int)
    else:
        train_idx, val_idx = np.flatnonzero(folds != cfg.fold), np.flatnonzero(folds == cfg.fold)
    if cfg.max_train_images:
        rng = np.random.default_rng(cfg.seed)
        train_idx = np.sort(rng.choice(train_idx, min(cfg.max_train_images, len(train_idx)), replace=False))
        val_idx = np.sort(rng.choice(val_idx, min(cfg.max_train_images // 2, len(val_idx)), replace=False)) \
            if len(val_idx) else val_idx

    train_tf, eval_tf = make_transforms(cfg.image_size)
    gen = torch.Generator().manual_seed(cfg.seed)
    train_loader = DataLoader(HamImages([paths[i] for i in train_idx], labels[train_idx], train_tf),
                              batch_size=cfg.batch_size, shuffle=True, num_workers=cfg.num_workers,
                              generator=gen, persistent_workers=cfg.num_workers > 0)
    val_loader = DataLoader(HamImages([paths[i] for i in val_idx], labels[val_idx], eval_tf),
                            batch_size=64, num_workers=cfg.num_workers,
                            persistent_workers=cfg.num_workers > 0) if len(val_idx) else None

    model, model_info = build_model(cfg.model, len(CLASSES), pretrained=cfg.pretrained)
    weights = class_weights(labels[train_idx], len(CLASSES))
    loss_fn = nn.CrossEntropyLoss(weight=weights)
    opt = torch.optim.AdamW(trainable_parameters(model), lr=cfg.lr, weight_decay=cfg.weight_decay)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=cfg.epochs)

    started = datetime.now(timezone.utc)
    run_id = f"{cfg.model}-fold{'all' if cfg.fold is None else cfg.fold}-lr{cfg.lr:g}-{started:%Y%m%dT%H%M%SZ}"
    history, best, best_state, stale = [], None, None, 0
    for epoch in range(1, cfg.epochs + 1):
        t0 = time.perf_counter()
        set_train_mode(model, cfg.model)
        total, n = 0.0, 0
        for x, y in train_loader:
            opt.zero_grad(set_to_none=True)
            loss = loss_fn(model(x), y)
            loss.backward()
            opt.step()
            total += loss.item() * len(y)
            n += len(y)
        sched.step()
        row = {"epoch": epoch, "train_loss": total / n, "lr": opt.param_groups[0]["lr"]}
        if val_loader is not None:
            proba, y_val = predict(model, val_loader)
            m = multiclass_metrics(y_val, proba)
            row |= {"val_" + k: m[k] for k in ("balanced_accuracy", "macro_f1", "accuracy", "macro_auroc_ovr")}
            if best is None or m[SELECTION_METRIC] > best["metrics"][SELECTION_METRIC]:
                best = {"epoch": epoch, "metrics": m, "proba": proba, "y": y_val}
                best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
                stale = 0
            else:
                stale += 1
        row["seconds"] = round(time.perf_counter() - t0, 1)
        history.append(row)
        log(json.dumps(row))
        if val_loader is not None and stale >= cfg.patience:
            break
    if best_state is None:  # refit mode: keep the final epoch
        best_state = model.state_dict()

    weights_dir = Path(runs_dir) / run_id
    weights_dir.mkdir(parents=True, exist_ok=True)
    torch.save(best_state, weights_dir / "model.pt")
    weights_sha256 = sha256(weights_dir / "model.pt")

    record = {
        "run_id": run_id, "task": "ham10000_7class", "config": asdict(cfg), "model_info": model_info,
        "selection_metric": SELECTION_METRIC, "classes": list(CLASSES),
        "provenance": {"git": git_state(), "python": platform.python_version(), "torch": torch.__version__,
                       "torchvision": torchvision.__version__, "metadata_sha256": metadata_sha,
                       "split_file": Path(split_file).name, "split_fingerprint": split_fp,
                       "started_utc": started.isoformat(),
                       "finished_utc": datetime.now(timezone.utc).isoformat()},
        "n_train": int(len(train_idx)), "n_val": int(len(val_idx)),
        "class_weights": [round(float(w), 4) for w in weights],
        "history": history,
        "best_epoch": best["epoch"] if best else None,
        "val_metrics": best["metrics"] if best else None,
        "val_predictions": ({meta["image_id"].iloc[i]: [round(float(p), 5) for p in best["proba"][k]]
                             for k, i in enumerate(val_idx)} if best else None),
        "weights_file": f"runs/{run_id}/model.pt (git-ignored)",
        "weights_sha256": weights_sha256,
        "note": "Research prototype. Development-CV evidence only; not a diagnosis.",
    }
    out = Path(results_dir) / "ham10000" / "runs" / f"{run_id}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=1) + "\n")
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Train one model on one HAM10000 fold.")
    p.add_argument("--model", choices=MODEL_NAMES, required=True)
    p.add_argument("--fold", type=lambda s: None if s == "all" else int(s), required=True,
                   help="0-4, or 'all' to refit on all development images")
    p.add_argument("--lr", type=float, required=True)
    p.add_argument("--epochs", type=int, required=True)
    p.add_argument("--patience", type=int, default=4)
    p.add_argument("--batch-size", type=int, default=32)
    p.add_argument("--num-workers", type=int, default=4)
    p.add_argument("--threads", type=int, default=8)
    p.add_argument("--max-train-images", type=int, default=None)
    p.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    p.add_argument("--results", type=Path, default=DEFAULT_RESULTS, help="where the run record is written")
    p.add_argument("--runs", type=Path, default=DEFAULT_RUNS, help="where weights are written (git-ignored)")
    a = p.parse_args(argv)
    cfg = TrainConfig(model=a.model, fold=a.fold, lr=a.lr, epochs=a.epochs, patience=a.patience,
                      batch_size=a.batch_size, num_workers=a.num_workers, threads=a.threads,
                      max_train_images=a.max_train_images)
    out = run(cfg, data_root=a.data_root, results_dir=a.results, runs_dir=a.runs,
              log=lambda s: print(s, flush=True))
    rec = json.loads(out.read_text())
    print(f"Wrote {out}")
    if rec["val_metrics"]:
        m = rec["val_metrics"]
        print(f"best epoch {rec['best_epoch']}: balanced_accuracy {m['balanced_accuracy']:.4f}, "
              f"macro_f1 {m['macro_f1']:.4f}, macro_auroc {m['macro_auroc_ovr']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
