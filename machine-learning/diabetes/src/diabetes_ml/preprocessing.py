"""Preprocessing that lives INSIDE the serialized model pipeline.

Because every learned step (imputation medians, scaling statistics) is part of
the pipeline, it is fitted only on the rows passed to ``fit`` — i.e. on the
training fold — and the exact same transformation is applied at inference.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


class ZeroToMissing(TransformerMixin, BaseEstimator):
    """Replace 0 with NaN in the named columns (0 = "not measured"). Stateless."""

    def __init__(self, columns: tuple[str, ...] = ()):
        self.columns = columns

    def fit(self, X: pd.DataFrame, y=None):
        if not isinstance(X, pd.DataFrame):
            raise TypeError("ZeroToMissing requires a pandas DataFrame with named columns")
        missing = set(self.columns) - set(X.columns)
        if missing:
            raise ValueError(f"Columns not found: {sorted(missing)}")
        self.feature_names_in_ = np.asarray(X.columns, dtype=object)
        self.n_features_in_ = X.shape[1]
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        if list(X.columns) != list(self.feature_names_in_):
            raise ValueError("Column names/order differ from those seen during fit")
        X = X.copy()
        cols = list(self.columns)
        X[cols] = X[cols].replace(0, np.nan)
        return X

    def get_feature_names_out(self, input_features=None):
        return self.feature_names_in_


def build_preprocessor(zero_as_missing: tuple[str, ...] = ()) -> Pipeline:
    """Zero-to-missing (optional) → median imputation → standardisation."""
    steps = []
    if zero_as_missing:
        steps.append(("zero_to_missing", ZeroToMissing(zero_as_missing)))
    steps += [
        ("impute", SimpleImputer(strategy="median")),
        ("scale", StandardScaler()),
    ]
    return Pipeline(steps)
