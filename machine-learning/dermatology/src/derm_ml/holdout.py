"""One-time evaluation of the final dermatology model on the ISIC 2018 Task 3 test set (decision #41).

Protocol, committed before any test image is scored:
1. Refuse if a hold-out record already exists (write-once).
2. Check the refit run BEFORE the test labels are read: it must be a refit on all development
   images (no fold) with exactly the chosen settings (ResNet-18 fine-tuned, lr 3e-4, 11 epochs,
   seed 20261201, 224 px, ImageNet start), from clean committed code, and its weights file must
   match the SHA-256 in its record.
3. Read the test labels only if their checksum matches the dataset registry. ``ISIC_0035068`` has a
   label but no image in the official archive and is excluded; any other missing image is an error.
4. Score every remaining test image once with the evaluation transform (no test-time augmentation),
   take the arg-max class, and report balanced accuracy (the predeclared metric), macro-F1, macro
   AUROC (one-vs-rest), accuracy, per-class recall/precision and the confusion matrix.
5. 95% percentile intervals from 2,000 bootstrap resamples of whole lesions (seed 20261201), the
   method used for the diabetes test (images of one lesion are not independent).
6. Write the record, a Markdown summary and per-image scores keyed by public image id. Nothing is
   selected or tuned from these results.

The test set comes from the same clinics as the development set plus one external source, and its
lesion ids cannot be linked to the development ids: describe it as a "same-source external test set",
not as independent external validation (docs/claude/DERMATOLOGY_DATA_AUDIT.md).
Research prototype; scores are model outputs, not diagnoses.

CLI (from machine-learning/dermatology, after the refit):
  PYTHONPATH=src python -m derm_ml.holdout --refit results/ham10000/runs/resnet18-foldall-lr0.0003-<UTC>.json
"""
from __future__ import annotations

import argparse
import gzip
import io
import json
import platform
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torchvision
from sklearn.metrics import confusion_matrix, f1_score, roc_auc_score
from torch.utils.data import DataLoader

from .data import CLASSES, DEFAULT_DATA_ROOT, sha256
from .metrics import SELECTION_METRIC, multiclass_metrics
from .models import build_model
from .splits import DEFAULT_RESULTS
from .train import DEFAULT_RUNS, HamImages, git_state, make_transforms, predict

LABELS_FILE = "ISIC2018_Task3_Test_GroundTruth.csv"
LABELS_SHA256 = "40ec93c1a1264586cd1a3b636b2fbc2c46c7c4c17eb5c05115939c045ffa7896"  # DATASET_REGISTRY.md
EXPECTED_LABEL_ROWS = 1512
KNOWN_MISSING = ("ISIC_0035068",)  # labelled, but not in the official image archive
IMAGES_DIR = "isic2018_test_images"
RECORD_NAME = "holdout_isic2018"
N_BOOT = 2000
BOOT_SEED = 20261201


@dataclass(frozen=True)
class HoldoutProtocol:
    model: str
    lr: float
    epochs: int
    seed: int
    image_size: int
    pretrained: bool


# Decision #41 (Alice, 2026-12-05): ResNet-18 fine-tuned, refit for a fixed 11 epochs (CV best epochs 11, 6, 14, 14, 10).
PROTOCOL = HoldoutProtocol(model="resnet18", lr=3e-4, epochs=11, seed=20261201, image_size=224, pretrained=True)


class HoldoutError(RuntimeError):
    """The one-time evaluation cannot run as declared."""


def check_refit(record_path: Path, runs_dir: Path = DEFAULT_RUNS, protocol: HoldoutProtocol = PROTOCOL,
                require_clean: bool = True) -> dict:
    rec = json.loads(Path(record_path).read_text())
    cfg = rec["config"]
    if cfg.get("fold") is not None or rec.get("n_val"):
        raise HoldoutError(f"{rec['run_id']}: not a refit on all development images (fold={cfg.get('fold')})")
    if cfg.get("max_train_images"):
        raise HoldoutError(f"{rec['run_id']}: smoke run (max_train_images={cfg['max_train_images']})")
    expected = asdict(protocol)
    for key, want in expected.items():
        got = cfg.get(key)
        if (abs(float(got) - want) > 1e-12) if key == "lr" else got != want:
            raise HoldoutError(f"{rec['run_id']}: {key}={got!r}, protocol requires {want!r}")
    if len(rec["history"]) != protocol.epochs:
        raise HoldoutError(f"{rec['run_id']}: trained {len(rec['history'])} epochs, protocol requires {protocol.epochs}")
    if require_clean and rec["provenance"]["git"]["dirty"] is not False:
        raise HoldoutError(f"{rec['run_id']}: the refit did not come from clean committed code")
    weights = Path(runs_dir) / rec["run_id"] / "model.pt"
    if not weights.is_file():
        raise HoldoutError(f"weights not found: {weights}")
    if not rec.get("weights_sha256") or sha256(weights) != rec["weights_sha256"]:
        raise HoldoutError(f"{weights}: SHA-256 does not match the refit record")
    return rec


def load_test_set(data_root: Path = DEFAULT_DATA_ROOT, expected_sha256: str = LABELS_SHA256,
                  expected_rows: int = EXPECTED_LABEL_ROWS, known_missing=KNOWN_MISSING):
    """Return (labels of scorable images, labels sha256, excluded image ids)."""
    path = Path(data_root) / LABELS_FILE
    if not path.is_file():
        raise HoldoutError(f"test labels not found: {path}")
    digest = sha256(path)
    if digest != expected_sha256:
        raise HoldoutError(f"checksum mismatch for {path.name}: {digest}")
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    if len(df) != expected_rows:
        raise HoldoutError(f"expected {expected_rows} label rows, found {len(df)}")
    if df["image_id"].duplicated().any() or sorted(set(df["dx"]) - set(CLASSES)):
        raise HoldoutError("duplicate image ids or unknown labels in the test file")
    present = df["image_id"].map(lambda i: (Path(data_root) / IMAGES_DIR / f"{i}.jpg").is_file())
    missing = sorted(df.loc[~present, "image_id"])
    unexpected = sorted(set(missing) - set(known_missing))
    if unexpected:
        raise HoldoutError(f"test images missing: {unexpected[:5]}")
    return df[present].reset_index(drop=True), digest, missing


def lesion_resample(rows_by_lesion: list[np.ndarray], rng: np.random.Generator) -> np.ndarray:
    """Row indices of one bootstrap sample that draws whole lesions with replacement."""
    pick = rng.integers(0, len(rows_by_lesion), len(rows_by_lesion))
    return np.concatenate([rows_by_lesion[k] for k in pick])


def _point(y: np.ndarray, proba: np.ndarray, n: int) -> dict:
    """Metrics of one sample; NaN where a metric is undefined because a class is absent."""
    pred = proba.argmax(axis=1)
    present = np.bincount(y, minlength=n) > 0
    predicted = np.bincount(pred, minlength=n) > 0
    hits = np.bincount(y[pred == y], minlength=n)
    recall = np.where(present, hits / np.maximum(np.bincount(y, minlength=n), 1), np.nan)
    precision = np.where(predicted, hits / np.maximum(np.bincount(pred, minlength=n), 1), np.nan)
    all_present = bool(present.all())
    out = {"balanced_accuracy": float(np.mean(recall)) if all_present else np.nan,
           "macro_f1": float(f1_score(y, pred, labels=list(range(n)), average="macro", zero_division=0))
           if all_present else np.nan,
           "macro_auroc_ovr": float(roc_auc_score(y, proba, multi_class="ovr", average="macro", labels=list(range(n))))
           if all_present else np.nan,
           "accuracy": float(np.mean(pred == y))}
    out |= {f"recall_{c}": recall[i] for i, c in enumerate(CLASSES[:n])}
    out |= {f"precision_{c}": precision[i] for i, c in enumerate(CLASSES[:n])}
    return out


def lesion_bootstrap(y, proba, lesions, n_boot: int = N_BOOT, seed: int = BOOT_SEED) -> dict:
    """95% percentile intervals over lesion resamples. Intervals with < 90% valid resamples are None."""
    y, proba = np.asarray(y), np.asarray(proba, dtype=float)
    inv = np.unique(np.asarray(lesions), return_inverse=True)[1]
    rows_by = [np.flatnonzero(inv == k) for k in range(inv.max() + 1)]
    rng = np.random.default_rng(seed)
    samples = [_point(y[idx], proba[idx], proba.shape[1]) for idx in (lesion_resample(rows_by, rng) for _ in range(n_boot))]
    out = {}
    for key in samples[0]:
        vals = np.array([s[key] for s in samples], dtype=float)
        valid = vals[~np.isnan(vals)]
        ok = len(valid) >= 0.9 * n_boot
        lo, hi = (float(v) for v in np.quantile(valid, [0.025, 0.975])) if ok else (None, None)
        out[key] = {"lo": lo, "hi": hi, "n_valid": int(len(valid))}
    return out


def _scores_csv(df: pd.DataFrame, proba: np.ndarray) -> bytes:
    table = df[["image_id", "lesion_id", "dx"]].copy()
    table["pred"] = [CLASSES[i] for i in proba.argmax(axis=1)]
    for i, c in enumerate(CLASSES):
        table[f"p_{c}"] = np.round(proba[:, i], 6)
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0) as gz:
        gz.write(table.to_csv(index=False, lineterminator="\n").encode())
    return buf.getvalue()


def _markdown(rec: dict) -> str:
    m = rec["metrics"]

    def ci(d):
        return f"{d['value']:.3f} [{d['lo']:.3f}, {d['hi']:.3f}]" if d["lo"] is not None else f"{d['value']:.3f}"
    lines = [
        "# ISIC 2018 Task 3 test set: one-time evaluation (decision #41)", "",
        f"Model: ResNet-18 fine-tuned, refit on all {rec['refit']['n_train']:,} development images for "
        f"{rec['protocol']['epochs']} epochs (`{rec['refit']['run_id']}`, code `{rec['refit']['commit'][:10]}`). "
        f"Test: {rec['n_images']:,} images of {rec['n_lesions']:,} lesions; excluded: "
        f"{', '.join(rec['excluded_images']) or 'none'} (label without image).", "",
        rec["note"], "",
        "| Metric | Value [95% CI, lesion bootstrap] |", "|---|---|",
    ]
    for key, label in (("balanced_accuracy", "Balanced accuracy (predeclared)"), ("macro_f1", "Macro-F1"),
                       ("macro_auroc_ovr", "Macro AUROC (one-vs-rest)"), ("accuracy", "Accuracy")):
        lines.append(f"| {label} | {ci(m[key])} |")
    lines += ["", "| Class | n | Recall [95% CI] | Precision [95% CI] |", "|---|---|---|---|"]
    for c in CLASSES:
        lines.append(f"| {c} | {m['support'][c]} | {ci(m['recall'][c])} | {ci(m['precision'][c])} |")
    lines += ["", "Confusion matrix (rows = true, columns = predicted; order " + ", ".join(CLASSES) + "):", "",
              "```", *(" ".join(f"{v:5d}" for v in row) for row in m["confusion_matrix"]), "```", ""]
    return "\n".join(lines)


def evaluate(refit_record: Path, data_root: Path = DEFAULT_DATA_ROOT, results_dir: Path = DEFAULT_RESULTS,
             runs_dir: Path = DEFAULT_RUNS, protocol: HoldoutProtocol = PROTOCOL, label_sha256: str = LABELS_SHA256,
             expected_label_rows: int = EXPECTED_LABEL_ROWS, known_missing=KNOWN_MISSING, n_boot: int = N_BOOT,
             require_clean: bool = True, num_workers: int = 4, threads: int = 8, log=print) -> Path:
    out_dir = Path(results_dir) / "ham10000"
    target = out_dir / f"{RECORD_NAME}.json"
    if target.exists():
        raise HoldoutError(f"{target} already exists: the hold-out is evaluated once.")
    git = git_state()
    if require_clean and git["dirty"] is not False:
        raise HoldoutError("code is not committed (or git is unavailable); commit before the one-time evaluation")
    refit = check_refit(refit_record, runs_dir, protocol, require_clean)  # before any test label is read

    df, labels_sha, excluded = load_test_set(data_root, label_sha256, expected_label_rows, known_missing)
    log(f"scoring {len(df)} test images once ({len(excluded)} excluded: {excluded})")
    torch.set_num_threads(threads)
    model, _ = build_model(protocol.model, len(CLASSES), pretrained=False)  # architecture only; weights below
    state = torch.load(Path(runs_dir) / refit["run_id"] / "model.pt", map_location="cpu", weights_only=True)
    model.load_state_dict(state)
    _, eval_tf = make_transforms(protocol.image_size)
    y = df["dx"].map({c: i for i, c in enumerate(CLASSES)}).to_numpy()
    paths = [Path(data_root) / IMAGES_DIR / f"{i}.jpg" for i in df["image_id"]]
    loader = DataLoader(HamImages(paths, y, eval_tf), batch_size=64, num_workers=num_workers)
    started = datetime.now(timezone.utc)
    proba, y_seen = predict(model, loader)
    assert (y_seen == y).all()

    point = multiclass_metrics(y, proba)
    log(f"bootstrap ({n_boot} lesion resamples)")
    boot = lesion_bootstrap(y, proba, df["lesion_id"].to_numpy(), n_boot=n_boot)

    def with_ci(value, key):
        return {"value": value, **boot[key]}
    metrics = {k: with_ci(point[k], k) for k in ("balanced_accuracy", "macro_f1", "macro_auroc_ovr", "accuracy")}
    metrics["recall"] = {c: with_ci(point["recall"][c], f"recall_{c}") for c in CLASSES}
    metrics["precision"] = {c: with_ci(point["precision"][c], f"precision_{c}") for c in CLASSES}
    metrics["support"] = point["support"]
    metrics["confusion_matrix"] = confusion_matrix(y, proba.argmax(axis=1), labels=list(range(len(CLASSES)))).tolist()

    scores_name = f"{RECORD_NAME}_scores.csv.gz"
    record = {
        "task": "ham10000_7class", "test_set": "ISIC 2018 Task 3 test (official ground truth)",
        "protocol": asdict(protocol), "decision": 41, "selection_metric": SELECTION_METRIC,
        "refit": {"run_id": refit["run_id"], "commit": refit["provenance"]["git"]["commit"],
                  "weights_sha256": refit["weights_sha256"], "n_train": refit["n_train"]},
        "labels_sha256": labels_sha, "n_images": int(len(df)), "n_lesions": int(df["lesion_id"].nunique()),
        "excluded_images": excluded, "classes": list(CLASSES), "metrics": metrics,
        "bootstrap": {"n_boot": n_boot, "seed": BOOT_SEED, "unit": "lesion", "interval": "95% percentile"},
        "scores_file": scores_name,
        "provenance": {"git": git, "python": platform.python_version(), "torch": torch.__version__,
                       "torchvision": torchvision.__version__, "started_utc": started.isoformat(),
                       "finished_utc": datetime.now(timezone.utc).isoformat()},
        "note": ("Same-source external test set (same clinics plus one external source; lesion ids cannot be linked "
                 "to the development set), not independent external validation. Evaluated once; nothing was "
                 "selected or tuned on it. Research prototype; not a diagnosis."),
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / scores_name).write_bytes(_scores_csv(df, proba))
    target.write_text(json.dumps(record, indent=1) + "\n")
    (out_dir / f"{RECORD_NAME}.md").write_text(_markdown(record))
    return target


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="One-time ISIC 2018 evaluation of the refit ResNet-18 (decision #41).")
    p.add_argument("--refit", type=Path, required=True, help="the refit run record (results/ham10000/runs/…foldall…json)")
    p.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    a = p.parse_args(argv)
    try:
        out = evaluate(a.refit, data_root=a.data_root, log=lambda s: print(s, flush=True))
    except HoldoutError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
