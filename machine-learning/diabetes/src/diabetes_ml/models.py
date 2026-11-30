"""Model families and bounded hyperparameter grids (ML_EXPERIMENTAL_PROTOCOL.md).

Grids are deliberately small: for small datasets, repeated validation is
preferred over large searches. Every estimator gets a fixed random_state.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from sklearn.base import ClassifierMixin
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.svm import SVC, LinearSVC
from sklearn.tree import DecisionTreeClassifier


@dataclass(frozen=True)
class ModelFamily:
    name: str
    role: str
    build: Callable[[int], ClassifierMixin]
    grid: dict[str, list]


def _families(large: bool) -> dict[str, ModelFamily]:
    """Families for a dataset; ``large`` switches to options that scale to ~250k rows."""
    balanced = [None, "balanced"]
    families = [
        ModelFamily("dummy", "floor (class prior)", lambda s: DummyClassifier(strategy="prior"), {}),
        ModelFamily(
            "logreg", "transparent linear baseline",
            lambda s: LogisticRegression(max_iter=2000, random_state=s),
            {"C": [0.01, 0.1, 1.0, 10.0], "class_weight": balanced},
        ),
        ModelFamily(
            "tree", "interpretable tree",
            lambda s: DecisionTreeClassifier(random_state=s),
            {"max_depth": [3, 5, 8, None], "min_samples_leaf": [1, 5, 20], "class_weight": balanced},
        ),
        ModelFamily(
            "random_forest", "bagging ensemble",
            lambda s: RandomForestClassifier(n_estimators=300, n_jobs=1, random_state=s),
            {"max_depth": [None, 8], "min_samples_leaf": [1, 5], "class_weight": [None, "balanced_subsample"]},
        ),
        ModelFamily(
            "hist_gb", "boosted tabular baseline",
            lambda s: HistGradientBoostingClassifier(max_iter=200, random_state=s),
            {"learning_rate": [0.05, 0.1], "max_leaf_nodes": [15, 31], "class_weight": balanced},
        ),
        ModelFamily(
            "svm", "margin classifier (RBF)",
            lambda s: SVC(kernel="rbf", gamma="scale", random_state=s),
            {"C": [0.1, 1.0, 10.0], "class_weight": balanced},
        ),
        ModelFamily(
            "mlp", "tabular neural network",
            lambda s: MLPClassifier(max_iter=500, early_stopping=True, random_state=s),
            {"hidden_layer_sizes": [(32,), (64, 32)], "alpha": [1e-4, 1e-3, 1e-2]},
        ),
    ]
    out = {f.name: f for f in families}
    if large:
        # RBF SVM is O(n^2) in memory/time; use a linear SVM at CDC scale (documented deviation).
        out["svm"] = ModelFamily(
            "svm", "margin classifier (linear; RBF infeasible at this scale)",
            lambda s: LinearSVC(random_state=s),
            {"C": [0.01, 0.1, 1.0], "class_weight": balanced},
        )
        out["random_forest"] = ModelFamily(
            "random_forest", "bagging ensemble",
            lambda s: RandomForestClassifier(n_estimators=200, n_jobs=1, random_state=s),
            {"max_depth": [12, None], "min_samples_leaf": [5, 20], "class_weight": [None, "balanced_subsample"]},
        )
        out["mlp"] = ModelFamily(
            "mlp", "tabular neural network",
            lambda s: MLPClassifier(max_iter=200, early_stopping=True, random_state=s),
            {"hidden_layer_sizes": [(32,), (64, 32)], "alpha": [1e-4, 1e-3]},
        )
    return out


MODEL_ORDER = ("dummy", "logreg", "tree", "random_forest", "hist_gb", "svm", "mlp")


def get_families(large: bool = False) -> dict[str, ModelFamily]:
    return _families(large)
