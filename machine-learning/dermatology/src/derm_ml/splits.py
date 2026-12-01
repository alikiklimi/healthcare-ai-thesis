"""Frozen lesion-aware cross-validation folds for HAM10000 (decision #24).

Every image of a lesion lands in the same fold, so the same lesion is never on
both sides of a train/validation split. Lesion ids that the data audit showed to
be the same lesion are merged first (docs/claude/DERMATOLOGY_DATA_AUDIT.md).
Folds are stratified by diagnosis and seeded. The split file is written once and
verified on every later run; a mismatch stops the run.

The ISIC 2018 Task 3 test set is not part of this split: it is the separate,
one-time hold-out and is never read here.

CLI (from machine-learning/dermatology):  PYTHONPATH=src python -m derm_ml.splits
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from .data import CLASSES, DEFAULT_DATA_ROOT, MetadataError, load_metadata

SPLIT_SEED = 20261201
N_FOLDS = 5
PACKAGE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RESULTS = PACKAGE_ROOT / "results"

# lesion_id -> lesion_id it is merged into. Evidence: near-identical images
# ISIC_0030074 / ISIC_0025226 (correlation 0.999), same dx, age, sex, site, source.
LESION_MERGES: dict[str, str] = {"HAM_0004919": "HAM_0000140"}


def make_groups(meta: pd.DataFrame, merges: dict[str, str] = LESION_MERGES) -> pd.Series:
    """Split-group id per image: the lesion id, after applying known merges."""
    return meta["lesion_id"].map(lambda lesion: merges.get(lesion, lesion))


def assign_folds(meta: pd.DataFrame, seed: int = SPLIT_SEED, n_folds: int = N_FOLDS,
                 merges: dict[str, str] = LESION_MERGES) -> pd.Series:
    """Fold number (0..n_folds-1) per image, stratified by dx, grouped by lesion."""
    groups = make_groups(meta, merges)
    if groups.groupby(groups).apply(lambda g: meta.loc[g.index, "dx"].nunique()).gt(1).any():
        raise MetadataError("A merged lesion group has conflicting diagnoses")
    splitter = StratifiedGroupKFold(n_splits=n_folds, shuffle=True, random_state=seed)
    folds = np.full(len(meta), -1)
    for fold, (_, val_idx) in enumerate(splitter.split(np.zeros(len(meta)), meta["dx"], groups)):
        folds[val_idx] = fold
    assert (folds >= 0).all()
    return pd.Series(folds, index=meta.index, name="fold")


def fingerprint(image_ids, folds) -> str:
    """Stable SHA-256 of the (image_id, fold) assignment."""
    pairs = sorted(zip(map(str, image_ids), map(int, folds)))
    return hashlib.sha256("\n".join(f"{i},{f}" for i, f in pairs).encode()).hexdigest()


def summarise(meta: pd.DataFrame, folds: pd.Series, groups: pd.Series) -> dict:
    table = pd.crosstab(folds, meta["dx"]).reindex(columns=list(CLASSES), fill_value=0)
    return {
        "images_per_fold": {int(f): int(n) for f, n in folds.value_counts().sort_index().items()},
        "groups_per_fold": {int(f): int(groups[folds == f].nunique()) for f in sorted(folds.unique())},
        "class_images_per_fold": {int(f): {c: int(table.loc[f, c]) for c in CLASSES} for f in table.index},
        "max_abs_class_share_deviation": float(
            (table.div(table.sum(axis=1), axis=0) - meta["dx"].value_counts(normalize=True)).abs().max().max()
        ),
    }


def build_record(meta: pd.DataFrame, metadata_sha: str, seed: int = SPLIT_SEED, n_folds: int = N_FOLDS,
                 merges: dict[str, str] = LESION_MERGES) -> dict:
    groups = make_groups(meta, merges)
    folds = assign_folds(meta, seed, n_folds, merges)
    spans = groups.groupby(groups).apply(lambda g: folds[g.index].nunique()).max()
    if spans != 1:
        raise AssertionError("A lesion group spans more than one fold")
    summary = summarise(meta, folds, groups)
    return {
        "dataset": "ham10000", "metadata_sha256": metadata_sha, "seed": seed, "n_folds": n_folds,
        "group": "lesion_id", "lesion_merges": merges, "n_images": int(len(meta)),
        "n_groups": int(groups.nunique()), "fingerprint": fingerprint(meta["image_id"], folds),
        **summary,
        "assignments": {i: int(f) for i, f in sorted(zip(meta["image_id"], folds))},
    }


def freeze_split(record: dict, out_dir: Path = DEFAULT_RESULTS) -> tuple[Path, bool]:
    """Write the split file if absent; otherwise verify it. Returns (path, created)."""
    path = Path(out_dir) / record["dataset"] / f"split_seed{record['seed']}.json"
    if path.exists():
        existing = json.loads(path.read_text())
        for key in ("fingerprint", "metadata_sha256", "n_folds", "lesion_merges"):
            if existing.get(key) != record[key]:
                raise RuntimeError(f"Frozen split {path} differs in '{key}'. Refusing to continue.")
        return path, False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=1) + "\n")
    return path, True


def load_split(meta: pd.DataFrame, path: Path) -> pd.Series:
    """Fold per image from a frozen split file (fails if any image is unassigned)."""
    assignments = json.loads(Path(path).read_text())["assignments"]
    missing = set(meta["image_id"]) - set(assignments)
    if missing:
        raise RuntimeError(f"{len(missing)} images have no fold in {path}")
    return meta["image_id"].map(assignments).rename("fold")


def markdown(record: dict) -> str:
    lines = [f"# HAM10000 frozen CV split (seed {record['seed']})", "",
             f"Lesion-aware stratified {record['n_folds']}-fold split of {record['n_images']:,} development "
             f"images in {record['n_groups']:,} lesion groups. Merges: {record['lesion_merges']}. "
             f"Fingerprint `{record['fingerprint'][:16]}…`; metadata sha256 `{record['metadata_sha256'][:16]}…`.",
             "The ISIC 2018 Task 3 test set is not part of this split.", "",
             "| Fold | Images | Lesions | " + " | ".join(CLASSES) + " |",
             "|---|---|---|" + "---|" * len(CLASSES)]
    for f, counts in record["class_images_per_fold"].items():
        lines.append(f"| {f} | {record['images_per_fold'][f]} | {record['groups_per_fold'][f]} | "
                     + " | ".join(str(counts[c]) for c in CLASSES) + " |")
    lines += ["", f"Largest deviation of a fold's class share from the overall share: "
              f"{record['max_abs_class_share_deviation']:.4f}."]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    parser.add_argument("--out", type=Path, default=DEFAULT_RESULTS)
    args = parser.parse_args(argv)
    try:
        meta, sha = load_metadata(args.data_root)
    except MetadataError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    record = build_record(meta, sha)
    path, created = freeze_split(record, args.out)
    path.with_suffix(".md").write_text(markdown(record))
    print(("Wrote" if created else "Verified") + f" {path}")
    print(markdown(record))
    return 0


if __name__ == "__main__":
    sys.exit(main())
