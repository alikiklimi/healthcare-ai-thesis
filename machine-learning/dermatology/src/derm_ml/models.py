"""Model families for decision #25 / #29.

* ``small_cnn``        baseline CNN trained from scratch.
* ``resnet18``         ImageNet-pretrained ResNet-18, all layers fine-tuned.
* ``resnet18_frozen``  ImageNet-pretrained ResNet-18 as a fixed feature extractor;
                       only the final linear layer is trained (BatchNorm kept in eval mode).

Pretrained weights come only from torchvision's official URL. The download is
checked against the hash prefix in the file name (``check_hash=True``) and loaded
with ``weights_only=True`` (no arbitrary pickle code). The full SHA-256 of the
cached file is returned for the run record.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import torch
from torch import nn
from torch.hub import get_dir, load_state_dict_from_url
from torchvision import models

MODEL_NAMES = ("small_cnn", "resnet18", "resnet18_frozen")
RESNET18_URL = models.ResNet18_Weights.IMAGENET1K_V1.url


def small_cnn(n_classes: int) -> nn.Module:
    def block(i, o):
        return nn.Sequential(nn.Conv2d(i, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.ReLU(inplace=True),
                             nn.Conv2d(o, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.ReLU(inplace=True),
                             nn.MaxPool2d(2))
    return nn.Sequential(block(3, 32), block(32, 64), block(64, 128), block(128, 256),
                         nn.AdaptiveAvgPool2d(1), nn.Flatten(), nn.Dropout(0.3), nn.Linear(256, n_classes))


def load_pretrained_resnet18() -> tuple[dict, str]:
    state = load_state_dict_from_url(RESNET18_URL, progress=False, check_hash=True, weights_only=True)
    cached = Path(get_dir()) / "checkpoints" / Path(RESNET18_URL).name
    digest = hashlib.sha256(cached.read_bytes()).hexdigest() if cached.exists() else None
    return state, digest


def build_model(name: str, n_classes: int, pretrained: bool = True) -> tuple[nn.Module, dict]:
    """Return (model, info). ``pretrained=False`` is for tests only."""
    if name == "small_cnn":
        return small_cnn(n_classes), {"pretrained": None}
    if name in ("resnet18", "resnet18_frozen"):
        model = models.resnet18(weights=None)
        info = {"pretrained": None}
        if pretrained:
            state, digest = load_pretrained_resnet18()
            model.load_state_dict(state)
            info = {"pretrained": RESNET18_URL, "weights_sha256": digest}
        model.fc = nn.Linear(model.fc.in_features, n_classes)
        if name == "resnet18_frozen":
            for p in model.parameters():
                p.requires_grad = False
            for p in model.fc.parameters():
                p.requires_grad = True
        return model, info
    raise ValueError(f"Unknown model: {name}")


def set_train_mode(model: nn.Module, name: str) -> None:
    """Train mode, except a frozen backbone keeps BatchNorm statistics fixed."""
    model.train()
    if name == "resnet18_frozen":
        for module in model.modules():
            if isinstance(module, nn.BatchNorm2d):
                module.eval()


def trainable_parameters(model: nn.Module):
    return [p for p in model.parameters() if p.requires_grad]
