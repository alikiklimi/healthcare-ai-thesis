"""Dataset specifications and validating loaders.

Every dataset has its own feature set and target definition; they are never
concatenated. Category-to-number mappings here are fixed lookups (not learned
from data), so applying them before splitting cannot leak information.
Checksums come from docs/claude/DATASET_REGISTRY.md.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd


class DatasetError(ValueError):
    """The file does not match its registered specification."""


@dataclass(frozen=True)
class DatasetSpec:
    id: str
    relative_path: str
    target: str
    features: tuple[str, ...]
    header: bool
    positive_label: object = 1
    # Fixed value mappings per column (also used for the target), applied before validation.
    value_maps: dict[str, dict[object, int]] = field(default_factory=dict)
    # Columns where 0 means "not measured"; converted to missing INSIDE the model pipeline.
    zero_as_missing: tuple[str, ...] = ()
    # Keep identical feature rows in the same fold/split (prevents duplicate leakage).
    group_duplicates: bool = False
    expected_rows: int | None = None
    sha256: str | None = None
    notes: str = ""
    # Exact column order in the file, if it differs from features + target.
    file_columns: tuple[str, ...] | None = None

    @property
    def columns(self) -> list[str]:
        return list(self.file_columns) if self.file_columns else [*self.features, self.target]


PIMA_FEATURES = (
    "Pregnancies", "Glucose", "BloodPressure", "SkinThickness",
    "Insulin", "BMI", "DiabetesPedigreeFunction", "Age",
)

EARLY_STAGE_SYMPTOMS = (
    "Polyuria", "Polydipsia", "sudden weight loss", "weakness", "Polyphagia",
    "Genital thrush", "visual blurring", "Itching", "Irritability", "delayed healing",
    "partial paresis", "muscle stiffness", "Alopecia", "Obesity",
)

CDC_FEATURES = (
    "HighBP", "HighChol", "CholCheck", "BMI", "Smoker", "Stroke", "HeartDiseaseorAttack",
    "PhysActivity", "Fruits", "Veggies", "HvyAlcoholConsump", "AnyHealthcare", "NoDocbcCost",
    "GenHlth", "MentHlth", "PhysHlth", "DiffWalk", "Sex", "Age", "Education", "Income",
)

_YES_NO = {"No": 0, "Yes": 1}

SPECS: dict[str, DatasetSpec] = {
    "pima": DatasetSpec(
        id="pima",
        relative_path="pima/pima-indians-diabetes.csv",
        target="Outcome",
        features=PIMA_FEATURES,
        header=False,
        zero_as_missing=("Glucose", "BloodPressure", "SkinThickness", "Insulin", "BMI"),
        group_duplicates=True,  # no duplicates observed; grouping is a no-op safeguard
        expected_rows=768,
        sha256="c1e0f7d59d2e366cff1ab9fee1796e1e381ea5da64c6d96ef4baabf1eda5f238",
        notes="Experiment 0 test rows were previously inspected; Pima results are development evidence.",
    ),
    "early_stage": DatasetSpec(
        id="early_stage",
        relative_path="early_stage/diabetes_data_upload.csv",
        target="class",
        features=("Age", "Gender", *EARLY_STAGE_SYMPTOMS),
        header=True,
        value_maps={
            "Gender": {"Female": 0, "Male": 1},
            "class": {"Negative": 0, "Positive": 1},
            **{s: _YES_NO for s in EARLY_STAGE_SYMPTOMS},
        },
        group_duplicates=True,  # 269 of 520 rows are exact duplicates
        expected_rows=520,
        sha256="7889d9d0beb7dd1ccc58da99f72763f16afb259b5dbbaa086f8195366ff66137",
        notes="Heavy duplication: only 251 unique rows. Group-aware splits are required.",
    ),
    "cdc_binary": DatasetSpec(
        id="cdc_binary",
        relative_path="cdc/diabetes_binary_health_indicators_BRFSS2015.csv",
        target="Diabetes_binary",
        features=CDC_FEATURES,
        header=True,
        # Identical answer patterns are expected among distinct respondents (1,566 duplicate
        # feature patterns have conflicting labels), so rows are not grouped. PROPOSED decision.
        group_duplicates=False,
        expected_rows=253680,
        sha256="19f367e3e3350768f0c144c5d73ee5b355f67a57eaaa86ca7bd8aec594d8b1d0",
        notes="Positive = diabetes; prediabetes is coded NEGATIVE in this file. Target choice pending (D1).",
        file_columns=("Diabetes_binary", *CDC_FEATURES),  # target is the FIRST column in the file
    ),
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_dataset(
    spec: DatasetSpec, data_root: Path, *, verify_checksum: bool = True
) -> tuple[pd.DataFrame, pd.Series, str]:
    """Load and validate a dataset. Returns (X, y, file_sha256); y is 0/1 ints."""
    path = Path(data_root) / spec.relative_path
    if not path.is_file():
        raise FileNotFoundError(
            f"{spec.id}: file not found at {path}. See docs/claude/DATASET_REGISTRY.md "
            "for the approved source and expected location."
        )
    checksum = sha256_file(path)
    if verify_checksum and spec.sha256 and checksum != spec.sha256:
        raise DatasetError(
            f"{spec.id}: SHA-256 {checksum} does not match the registry ({spec.sha256}). "
            "Use the registered file or record a new version in the registry."
        )

    if spec.header:
        df = pd.read_csv(path)
        if list(df.columns) != spec.columns:
            raise DatasetError(f"{spec.id}: columns {list(df.columns)} != expected {spec.columns}")
    else:
        df = pd.read_csv(path, header=None)
        if df.shape[1] != len(spec.columns):
            raise DatasetError(f"{spec.id}: expected {len(spec.columns)} columns, found {df.shape[1]}")
        df.columns = spec.columns

    if spec.expected_rows is not None and len(df) != spec.expected_rows:
        raise DatasetError(f"{spec.id}: expected {spec.expected_rows} rows, found {len(df)}")

    for column, mapping in spec.value_maps.items():
        unexpected = set(df[column].unique()) - set(mapping)
        if unexpected:
            raise DatasetError(f"{spec.id}: unexpected values in {column!r}: {sorted(map(str, unexpected))}")
        df[column] = df[column].map(mapping)

    if df.isna().any().any():
        raise DatasetError(f"{spec.id}: unexpected missing values")
    non_numeric = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
    if non_numeric:
        raise DatasetError(f"{spec.id}: non-numeric columns after mapping: {non_numeric}")

    y = df[spec.target]
    if not set(y.unique()) <= {0, 1}:
        raise DatasetError(f"{spec.id}: target must be binary 0/1, found {sorted(y.unique())}")
    X = df[list(spec.features)].astype(float)
    return X, y.astype(int), checksum
