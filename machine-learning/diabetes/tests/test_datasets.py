from dataclasses import replace

import pandas as pd
import pytest

from diabetes_ml.datasets import SPECS, DatasetError, load_dataset


def test_pima_loads_with_named_columns_and_int_target(pima_root):
    root, spec = pima_root
    X, y, sha = load_dataset(spec, root)
    assert list(X.columns) == list(spec.features)
    assert set(y.unique()) <= {0, 1} and y.dtype.kind == "i"
    assert len(sha) == 64


def test_early_stage_mapping_is_fixed_and_complete(early_root):
    root, spec = early_root
    X, y, _ = load_dataset(spec, root)
    assert set(X["Gender"].unique()) <= {0.0, 1.0}
    assert set(X["Polyuria"].unique()) <= {0.0, 1.0}
    raw = pd.read_csv(root / spec.relative_path)
    assert (y == (raw["class"] == "Positive").astype(int)).all()  # Positive → 1


def test_unexpected_category_is_rejected(early_root):
    root, spec = early_root
    path = root / spec.relative_path
    df = pd.read_csv(path)
    df.loc[0, "Polyuria"] = "Maybe"
    df.to_csv(path, index=False)
    with pytest.raises(DatasetError, match="unexpected values in 'Polyuria'"):
        load_dataset(spec, root)


def test_checksum_mismatch_is_rejected(pima_root):
    root, spec = pima_root
    with pytest.raises(DatasetError, match="does not match the registry"):
        load_dataset(replace(spec, sha256="0" * 64), root)


def test_row_count_mismatch_is_rejected(pima_root):
    root, spec = pima_root
    with pytest.raises(DatasetError, match="expected 1 rows"):
        load_dataset(replace(spec, expected_rows=1), root)


def test_reordered_header_is_rejected(early_root):
    root, spec = early_root
    path = root / spec.relative_path
    df = pd.read_csv(path)
    df[list(reversed(df.columns))].to_csv(path, index=False)
    with pytest.raises(DatasetError, match="columns"):
        load_dataset(spec, root)


def test_missing_file_gives_actionable_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="DATASET_REGISTRY"):
        load_dataset(SPECS["pima"], tmp_path)


def test_registered_specs_are_dataset_specific():
    assert SPECS["pima"].features != SPECS["early_stage"].features != SPECS["cdc_binary"].features
    assert SPECS["pima"].zero_as_missing and not SPECS["cdc_binary"].zero_as_missing
    assert "Pregnancies" not in SPECS["pima"].zero_as_missing and "Age" not in SPECS["pima"].zero_as_missing
    assert all(len(s.sha256) == 64 for s in SPECS.values())
