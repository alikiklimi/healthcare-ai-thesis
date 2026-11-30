"""Development/test split and cross-validation with optional duplicate grouping.

When ``group_duplicates`` is on, rows with identical features share a group, so
copies can never sit on both sides of a split (train vs validation, or
development vs test). Splits are stratified by class and seeded.
"""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold


def make_groups(X: pd.DataFrame, group_duplicates: bool) -> np.ndarray:
    """One group per distinct feature row if grouping, else one group per row."""
    if not group_duplicates:
        return np.arange(len(X))
    return pd.util.hash_pandas_object(X, index=False).to_numpy()


def dev_test_split(
    y: pd.Series, groups: np.ndarray, seed: int, n_splits: int = 5
) -> tuple[np.ndarray, np.ndarray]:
    """Hold out one stratified group-aware fold (~1/n_splits) as the final test set."""
    splitter = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    dev_idx, test_idx = next(splitter.split(np.zeros(len(y)), y, groups))
    return np.sort(dev_idx), np.sort(test_idx)


def outer_cv_splits(
    y: pd.Series, groups: np.ndarray, seed: int, n_splits: int, n_repeats: int
) -> list[tuple[int, int, np.ndarray, np.ndarray]]:
    """Repeated stratified group k-fold; returns (repeat, fold, train_idx, val_idx)."""
    splits = []
    for repeat in range(n_repeats):
        splitter = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed + repeat)
        for fold, (tr, va) in enumerate(splitter.split(np.zeros(len(y)), y, groups)):
            splits.append((repeat, fold, tr, va))
    return splits


def inner_cv(seed: int, n_splits: int) -> StratifiedGroupKFold:
    return StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)


def fingerprint(indices: np.ndarray) -> str:
    """Stable SHA-256 of a set of row indices (to prove a split is unchanged)."""
    data = np.sort(np.asarray(indices, dtype=np.int64)).tobytes()
    return hashlib.sha256(data).hexdigest()
