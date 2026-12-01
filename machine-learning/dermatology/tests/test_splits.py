"""Lesion-aware split (synthetic metadata only; no real images or metadata)."""
import json

import numpy as np
import pandas as pd
import pytest

from derm_ml.data import CLASSES, MetadataError, load_metadata
from derm_ml.splits import (
    assign_folds,
    build_record,
    freeze_split,
    load_split,
    main,
    make_groups,
)


def synthetic_meta(n_lesions=300, seed=0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    probs = np.array([0.03, 0.05, 0.11, 0.01, 0.11, 0.67, 0.02])
    rows, img = [], 0
    for k in range(n_lesions):
        dx = CLASSES[rng.choice(len(CLASSES), p=probs / probs.sum())]
        for _ in range(rng.integers(1, 4)):
            rows.append({"lesion_id": f"HAM_{k:07d}", "image_id": f"ISIC_{img:07d}", "dx": dx,
                         "dx_type": "histo", "age": "50.0", "sex": "male", "localization": "back",
                         "dataset": "synthetic"})
            img += 1
    return pd.DataFrame(rows)


def write_meta(tmp_path, meta):
    (tmp_path / "HAM10000_metadata.csv").write_text(meta.to_csv(index=False))
    return tmp_path


def test_every_lesion_in_exactly_one_fold_and_all_folds_used():
    meta = synthetic_meta()
    folds = assign_folds(meta, seed=1)
    assert meta.assign(f=folds).groupby("lesion_id")["f"].nunique().max() == 1
    assert sorted(folds.unique()) == [0, 1, 2, 3, 4]


def test_merged_lesions_share_a_fold():
    meta = synthetic_meta()
    a, b = meta["lesion_id"].iloc[0], meta[meta["dx"] == meta["dx"].iloc[0]]["lesion_id"].unique()[1]
    merges = {b: a}
    groups = make_groups(meta, merges)
    assert groups[meta["lesion_id"] == b].eq(a).all()
    for seed in range(5):
        folds = assign_folds(meta, seed=seed, merges=merges)
        assert folds[meta["lesion_id"].isin([a, b])].nunique() == 1


def test_merge_with_conflicting_dx_is_rejected():
    meta = synthetic_meta()
    a = meta["lesion_id"].iloc[0]
    other = meta[meta["dx"] != meta["dx"].iloc[0]]["lesion_id"].iloc[0]
    with pytest.raises(MetadataError):
        assign_folds(meta, merges={other: a})


def test_deterministic_and_seed_dependent():
    meta = synthetic_meta()
    assert assign_folds(meta, seed=3).equals(assign_folds(meta, seed=3))
    assert not assign_folds(meta, seed=3).equals(assign_folds(meta, seed=4))


def test_stratification_keeps_class_shares_close():
    meta = synthetic_meta(n_lesions=2000, seed=2)
    rec = build_record(meta, "x", seed=0)
    assert rec["max_abs_class_share_deviation"] < 0.03
    assert sum(rec["images_per_fold"].values()) == len(meta)


def test_freeze_writes_once_then_verifies_and_refuses_changes(tmp_path):
    meta = synthetic_meta()
    rec = build_record(meta, "abc", seed=0)
    path, created = freeze_split(rec, tmp_path)
    assert created and path.name == "split_seed0.json"
    assert freeze_split(rec, tmp_path) == (path, False)
    changed = build_record(meta, "abc", seed=0, merges={})  # different merges -> different record
    changed["fingerprint"] = rec["fingerprint"]
    with pytest.raises(RuntimeError):
        freeze_split(changed, tmp_path)
    other_data = dict(rec, metadata_sha256="def")
    with pytest.raises(RuntimeError):
        freeze_split(other_data, tmp_path)
    assert load_split(meta, path).tolist() == assign_folds(meta, seed=0).tolist()


def test_load_metadata_validation(tmp_path):
    meta = synthetic_meta(n_lesions=20)
    root = write_meta(tmp_path, meta)
    loaded, sha = load_metadata(root, expected_sha256=None, expected_rows=None)
    assert len(loaded) == len(meta) and len(sha) == 64
    with pytest.raises(MetadataError):
        load_metadata(root, expected_sha256="0" * 64, expected_rows=None)
    with pytest.raises(MetadataError):
        load_metadata(root, expected_sha256=None, expected_rows=10015)
    bad = meta.copy()
    bad.loc[0, "dx"] = "melanoma"
    with pytest.raises(MetadataError):
        load_metadata(write_meta(tmp_path, bad), expected_sha256=None, expected_rows=None)
    conflict = meta.copy()
    conflict.loc[1, "lesion_id"] = conflict.loc[0, "lesion_id"]
    conflict.loc[1, "dx"] = "vasc" if conflict.loc[0, "dx"] != "vasc" else "df"
    with pytest.raises(MetadataError):
        load_metadata(write_meta(tmp_path, conflict), expected_sha256=None, expected_rows=None)


def test_cli_reports_missing_metadata(tmp_path, capsys):
    assert main(["--data-root", str(tmp_path), "--out", str(tmp_path / "r")]) == 2
    assert "not found" in capsys.readouterr().err


def test_record_contains_no_patient_fields():
    rec = build_record(synthetic_meta(), "x", seed=0)
    text = json.dumps(rec)
    for field in ("age", "sex", "localization"):
        assert f'"{field}"' not in text
