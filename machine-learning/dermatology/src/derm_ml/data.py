"""HAM10000 metadata loading and validation (development set only)."""
from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_DATA_ROOT = REPO_ROOT / "data" / "raw" / "ham10000"

METADATA_FILE = "HAM10000_metadata.csv"
# docs/claude/DATASET_REGISTRY.md (verified 2026-12-01)
METADATA_SHA256 = "de17ec44cb25ea9c3f6378ba18d69224c740afd62e86ec2edc6a894d6aa663d3"
EXPECTED_ROWS = 10015
CLASSES = ("akiec", "bcc", "bkl", "df", "mel", "nv", "vasc")
REQUIRED_COLUMNS = ("lesion_id", "image_id", "dx", "dx_type", "age", "sex", "localization", "dataset")


class MetadataError(ValueError):
    """The metadata file is missing, altered or not in the expected format."""


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_metadata(
    data_root: Path = DEFAULT_DATA_ROOT,
    expected_sha256: str | None = METADATA_SHA256,
    expected_rows: int | None = EXPECTED_ROWS,
) -> tuple[pd.DataFrame, str]:
    """Return (metadata, sha256). Refuses altered files unless checks are disabled (tests)."""
    path = Path(data_root) / METADATA_FILE
    if not path.is_file():
        raise MetadataError(f"Metadata not found: {path}")
    digest = sha256(path)
    if expected_sha256 is not None and digest != expected_sha256:
        raise MetadataError(f"Checksum mismatch for {path.name}: {digest}")
    meta = pd.read_csv(path, dtype=str, keep_default_na=False)
    missing = [c for c in REQUIRED_COLUMNS if c not in meta.columns]
    if missing:
        raise MetadataError(f"Missing columns: {missing}")
    if expected_rows is not None and len(meta) != expected_rows:
        raise MetadataError(f"Expected {expected_rows} rows, found {len(meta)}")
    if meta["image_id"].duplicated().any():
        raise MetadataError("Duplicate image_id values")
    unknown = sorted(set(meta["dx"]) - set(CLASSES))
    if unknown:
        raise MetadataError(f"Unknown dx labels: {unknown}")
    conflicting = meta.groupby("lesion_id")["dx"].nunique()
    if (conflicting > 1).any():
        raise MetadataError(f"Lesions with conflicting dx: {list(conflicting[conflicting > 1].index[:5])}")
    return meta, digest
