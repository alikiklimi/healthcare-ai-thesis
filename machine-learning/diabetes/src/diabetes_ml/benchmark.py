"""Benchmark runner: nested, group-aware cross-validation on DEVELOPMENT data only.

The final test rows are separated first and are never passed to any fitting or
scoring code here; only their indices and fingerprint are recorded so the split
stays frozen. Final test evaluation is a separate, later step (D5).

Usage (from the repository root):
    python -m diabetes_ml.benchmark --dataset pima
    python -m diabetes_ml.benchmark --dataset all --n-jobs 4
(run with machine-learning/diabetes/src on PYTHONPATH, see README)
"""
from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.model_selection import GridSearchCV, cross_val_predict
from sklearn.pipeline import Pipeline

from diabetes_ml import __version__
from diabetes_ml.datasets import SPECS, DatasetSpec, load_dataset
from diabetes_ml.metrics import (
    METRIC_NAMES,
    THRESHOLD_METRICS,
    THRESHOLD_POLICIES,
    binary_metrics,
    calibration_summary,
    metrics_at_threshold,
    select_threshold,
)
from diabetes_ml.models import MODEL_ORDER, ModelFamily, get_families
from diabetes_ml.preprocessing import build_preprocessor
from diabetes_ml.splits import dev_test_split, fingerprint, inner_cv, make_groups, outer_cv_splits

ML_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = ML_ROOT.parents[1]
DEFAULT_DATA_ROOT = REPO_ROOT / "data" / "raw"
DEFAULT_RESULTS = ML_ROOT / "results"

# Fixed before any model comparison (DECISIONS.md). Changing it creates a new split.
SPLIT_SEED = 20261130
# PROPOSED primary selection metric, pending supervisor approval.
SELECTION_SCORING = "average_precision"
PROTOCOL_STATUS = "PROVISIONAL: protocol not yet frozen/approved; development (CV) results only"


@dataclass(frozen=True)
class CVConfig:
    outer_splits: int
    outer_repeats: int
    inner_splits: int
    large: bool = False


CV_CONFIGS: dict[str, CVConfig] = {
    "pima": CVConfig(outer_splits=5, outer_repeats=3, inner_splits=3),
    "early_stage": CVConfig(outer_splits=5, outer_repeats=3, inner_splits=3),
    "cdc_binary": CVConfig(outer_splits=5, outer_repeats=1, inner_splits=2, large=True),
}


def _scores(estimator, X):
    """Return (ranking scores, probabilities or None) for class 1."""
    if hasattr(estimator, "predict_proba"):
        proba = estimator.predict_proba(X)[:, list(estimator.classes_).index(1)]
        return proba, proba
    return estimator.decision_function(X), None


def training_oof_scores(model, X_train, y_train, groups_train, cfg: CVConfig, seed: int, n_jobs: int):
    """Out-of-fold class-1 scores on the TRAINING rows (for threshold selection).

    Uses the already-selected hyperparameters and the same group-aware inner CV,
    so no validation row is involved.
    """
    use_proba = hasattr(model, "predict_proba")
    method = "predict_proba" if use_proba else "decision_function"
    oof = cross_val_predict(
        clone(model), X_train, y_train, groups=groups_train,
        cv=inner_cv(seed, cfg.inner_splits), method=method, n_jobs=n_jobs,
    )
    return oof[:, list(model.classes_).index(1)] if use_proba else oof


def evaluate_family(
    family: ModelFamily,
    spec: DatasetSpec,
    X: pd.DataFrame,
    y: pd.Series,
    groups: np.ndarray,
    cfg: CVConfig,
    seed: int,
    n_jobs: int,
    scoring: str = SELECTION_SCORING,
) -> dict:
    """Nested CV for one model family on the given (development) rows."""
    folds = []
    for repeat, fold, tr, va in outer_cv_splits(y, groups, seed, cfg.outer_splits, cfg.outer_repeats):
        pipe = Pipeline([
            ("preprocess", build_preprocessor(spec.zero_as_missing)),
            ("model", family.build(seed)),
        ])
        start = time.perf_counter()
        if family.grid:
            search = GridSearchCV(
                pipe,
                {f"model__{k}": v for k, v in family.grid.items()},
                scoring=scoring,
                cv=inner_cv(seed, cfg.inner_splits),
                n_jobs=n_jobs,
                refit=True,
                error_score="raise",
            )
            search.fit(X.iloc[tr], y.iloc[tr], groups=groups[tr])
            model = search.best_estimator_
            best = {k.removeprefix("model__"): v for k, v in search.best_params_.items()}
        else:
            model = pipe.fit(X.iloc[tr], y.iloc[tr])
            best = {}

        # D4: thresholds chosen from training-row OOF scores, then applied to validation.
        oof = training_oof_scores(model, X.iloc[tr], y.iloc[tr], groups[tr], cfg, seed, n_jobs)
        fit_seconds = time.perf_counter() - start

        scores, proba = _scores(model, X.iloc[va])
        metrics = binary_metrics(y.iloc[va], model.predict(X.iloc[va]), scores, proba)
        thresholded = {
            policy: metrics_at_threshold(y.iloc[va], scores, select_threshold(y.iloc[tr], oof, policy))
            for policy in THRESHOLD_POLICIES
        }
        folds.append({
            "repeat": repeat, "fold": fold, "n_train": len(tr), "n_val": len(va),
            "best_params": {k: (list(v) if isinstance(v, tuple) else v) for k, v in best.items()},
            "fit_seconds": round(fit_seconds, 3), **metrics,
            "thresholded": thresholded,
            "calibration": calibration_summary(y.iloc[va], proba) if proba is not None else None,
        })
    return {"model": family.name, "role": family.role, "grid": _jsonable(family.grid),
            "folds": folds, "summary": summarise(folds)}


def summarise(folds: list[dict]) -> dict:
    summary = {}
    for name in METRIC_NAMES:
        values = [f[name] for f in folds if f[name] is not None]
        if values:
            summary[name] = {"mean": float(np.mean(values)), "std": float(np.std(values, ddof=1)) if len(values) > 1 else 0.0}
        else:
            summary[name] = None
    summary["pooled_confusion_matrix"] = np.sum([f["confusion_matrix"] for f in folds], axis=0).tolist()
    summary["total_fit_seconds"] = round(sum(f["fit_seconds"] for f in folds), 2)

    summary["thresholded"] = {}
    for policy in THRESHOLD_POLICIES:
        rows = [f["thresholded"][policy] for f in folds]
        summary["thresholded"][policy] = {
            name: _mean_sd([r[name] for r in rows]) for name in ("threshold", *THRESHOLD_METRICS)
        } | {"pooled_confusion_matrix": np.sum([r["confusion_matrix"] for r in rows], axis=0).tolist()}

    calibrations = [f["calibration"] for f in folds if f["calibration"] is not None]
    if calibrations:
        pooled = []
        for b in range(len(calibrations[0]["bins"])):
            n = sum(c["bins"][b]["n"] for c in calibrations)
            sp = sum(c["bins"][b]["sum_pred"] for c in calibrations)
            so = sum(c["bins"][b]["sum_obs"] for c in calibrations)
            first = calibrations[0]["bins"][b]
            pooled.append({"lo": first["lo"], "hi": first["hi"], "n": n,
                           "mean_pred": sp / n if n else None, "observed_rate": so / n if n else None})
        summary["calibration"] = {"ece": _mean_sd([c["ece"] for c in calibrations]), "pooled_bins": pooled}
    else:
        summary["calibration"] = None
    return summary


def _mean_sd(values: list[float]) -> dict:
    return {"mean": float(np.mean(values)), "std": float(np.std(values, ddof=1)) if len(values) > 1 else 0.0}


def _jsonable(obj):
    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    return obj


def _git_state() -> dict:
    def run(*args):
        try:
            return subprocess.run(["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return None
    status = run("status", "--porcelain", "--untracked-files=no")  # result files are new, not edits
    return {"commit": run("rev-parse", "HEAD"), "dirty": bool(status) if status is not None else None}


def freeze_split(out_dir: Path, spec: DatasetSpec, seed: int, dev_idx, test_idx, file_sha: str) -> dict:
    """Write (or verify) the frozen dev/test split for this dataset and seed."""
    record = {
        "dataset": spec.id, "dataset_sha256": file_sha, "seed": seed,
        "group_duplicates": spec.group_duplicates,
        "n_dev": len(dev_idx), "n_test": len(test_idx),
        "dev_fingerprint": fingerprint(dev_idx), "test_fingerprint": fingerprint(test_idx),
        "test_indices": [int(i) for i in test_idx],
    }
    path = out_dir / spec.id / f"split_seed{seed}.json"
    if path.exists():
        existing = json.loads(path.read_text())
        if existing["test_fingerprint"] != record["test_fingerprint"] or existing["dataset_sha256"] != file_sha:
            raise RuntimeError(f"Frozen split {path} does not match this data/seed. Refusing to continue.")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(record, indent=1) + "\n")
    return {k: v for k, v in record.items() if k != "test_indices"} | {"split_file": path.name}


def run_dataset(
    dataset_id: str,
    data_root: Path = DEFAULT_DATA_ROOT,
    out_dir: Path = DEFAULT_RESULTS,
    models: tuple[str, ...] = MODEL_ORDER,
    seed: int = SPLIT_SEED,
    n_jobs: int = -1,
    spec: DatasetSpec | None = None,
    cfg: CVConfig | None = None,
    verify_checksum: bool = True,
) -> Path:
    spec = spec or SPECS[dataset_id]
    cfg = cfg or CV_CONFIGS[dataset_id]
    X, y, file_sha = load_dataset(spec, data_root, verify_checksum=verify_checksum)
    groups = make_groups(X, spec.group_duplicates)

    dev_idx, test_idx = dev_test_split(y, groups, seed)
    split_info = freeze_split(out_dir, spec, seed, dev_idx, test_idx, file_sha)
    # From here on only development rows exist in this function.
    X_dev, y_dev, g_dev = X.iloc[dev_idx].reset_index(drop=True), y.iloc[dev_idx].reset_index(drop=True), groups[dev_idx]
    del X, y, groups

    families = get_families(cfg.large)
    started = datetime.now(timezone.utc)
    results = []
    for name in models:
        print(f"[{spec.id}] {name} …", flush=True)
        results.append(evaluate_family(families[name], spec, X_dev, y_dev, g_dev, cfg, seed, n_jobs))
        s = results[-1]["summary"]
        print(f"[{spec.id}] {name}: PR-AUC {s['pr_auc']['mean']:.3f} ± {s['pr_auc']['std']:.3f}, "
              f"recall {s['recall']['mean']:.3f}, {s['total_fit_seconds']}s", flush=True)

    run_id = f"{spec.id}-{started:%Y%m%dT%H%M%SZ}"
    report = {
        "run_id": run_id,
        "status": PROTOCOL_STATUS,
        "started_utc": started.isoformat(timespec="seconds"),
        "finished_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "git": _git_state(),
        "environment": {
            "python": platform.python_version(), "platform": platform.platform(),
            "scikit_learn": sklearn.__version__, "numpy": np.__version__,
            "pandas": pd.__version__, "joblib": joblib.__version__, "diabetes_ml": __version__,
        },
        "dataset": {
            "id": spec.id, "file": spec.relative_path, "sha256": file_sha, "target": spec.target,
            "positive_label": "1", "notes": spec.notes,
            "dev_prevalence": float(y_dev.mean()), "dev_rows": len(y_dev),
            "dev_distinct_groups": int(len(np.unique(g_dev))),
        },
        "split": split_info,
        "cv": asdict(cfg) | {"seed": seed, "selection_scoring": SELECTION_SCORING,
                             "zero_as_missing_in_pipeline": list(spec.zero_as_missing),
                             "threshold_policies": list(THRESHOLD_POLICIES),
                             "threshold_selection": "out-of-fold scores on outer-training rows (inner CV)"},
        "results": results,
    }
    out_path = out_dir / spec.id / f"{run_id}.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(_jsonable(report), indent=1) + "\n")
    out_path.with_suffix(".md").write_text(markdown_summary(report))
    print(f"[{spec.id}] wrote {out_path}")
    return out_path


def markdown_summary(report: dict) -> str:
    def fmt(m):
        return "n/a" if m is None else f"{m['mean']:.3f} ± {m['std']:.3f}"
    cv = report["cv"]
    lines = [
        f"# Benchmark {report['run_id']}",
        "",
        f"**Status:** {report['status']}. Research prototype; scores are not clinical risk.",
        "",
        f"- Dataset: `{report['dataset']['id']}` (sha256 `{report['dataset']['sha256'][:12]}…`), "
        f"development rows {report['dataset']['dev_rows']} "
        f"({report['dataset']['dev_distinct_groups']} distinct groups), prevalence {report['dataset']['dev_prevalence']:.3f}",
        f"- Final test rows held out and untouched: {report['split']['n_test']} (fingerprint `{report['split']['test_fingerprint'][:12]}…`)",
        f"- Nested CV: outer {cv['outer_splits']}-fold × {cv['outer_repeats']} repeat(s), inner {cv['inner_splits']}-fold, "
        f"group-aware duplicates={report['split']['group_duplicates']}, seed {cv['seed']}, selection metric `{cv['selection_scoring']}`",
        f"- Code `{(report['git']['commit'] or 'unknown')[:10]}`{' (dirty)' if report['git']['dirty'] else ''}, "
        f"scikit-learn {report['environment']['scikit_learn']}, Python {report['environment']['python']}",
        "",
        "Mean ± SD across outer folds; threshold-based metrics at each model's default threshold.",
        "",
        "| Model | PR-AUC | ROC-AUC | Recall | Specificity | Precision | F1 | Balanced acc. | Accuracy | Brier |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in report["results"]:
        s = r["summary"]
        lines.append("| " + " | ".join([r["model"]] + [fmt(s[k]) for k in (
            "pr_auc", "roc_auc", "recall", "specificity", "precision", "f1",
            "balanced_accuracy", "accuracy", "brier")]) + " |")
    lines += ["", "Pooled confusion matrices `[[TN, FP], [FN, TP]]` (summed over outer folds; each row counted once per repeat):", ""]
    lines += [f"- {r['model']}: `{r['summary']['pooled_confusion_matrix']}`" for r in report["results"]]

    if report["results"] and "thresholded" in report["results"][0]["summary"]:
        for policy in report["cv"].get("threshold_policies", []):
            lines += [
                "", f"## Threshold policy `{policy}`", "",
                "Threshold chosen per outer fold from out-of-fold scores on that fold's TRAINING rows, "
                "then applied once to its validation rows. Thresholds are on each model's score scale "
                "(probability, or SVM decision value).", "",
                "| Model | Threshold | Recall | Specificity | Precision | F1 | Balanced acc. | Accuracy |",
                "|---|---|---|---|---|---|---|---|",
            ]
            for r in report["results"]:
                t = r["summary"]["thresholded"][policy]
                lines.append("| " + " | ".join([r["model"]] + [fmt(t[k]) for k in (
                    "threshold", "recall", "specificity", "precision", "f1", "balanced_accuracy", "accuracy")]) + " |")
            lines += ["", "Pooled confusion matrices:", ""]
            lines += [f"- {r['model']}: `{r['summary']['thresholded'][policy]['pooled_confusion_matrix']}`"
                      for r in report["results"]]

        lines += ["", "## Calibration (uncalibrated model probabilities)", "",
                  "Expected calibration error (10 equal-width bins), mean ± SD over outer folds. "
                  "n/a = model has no probabilities. Lower is better; 0 = perfectly calibrated on these folds.", "",
                  "| Model | ECE | Brier |", "|---|---|---|"]
        for r in report["results"]:
            cal = r["summary"]["calibration"]
            lines.append(f"| {r['model']} | {fmt(cal['ece']) if cal else 'n/a'} | {fmt(r['summary']['brier'])} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Diabetes benchmark (development CV only)")
    parser.add_argument("--dataset", required=True, choices=[*SPECS, "all"])
    parser.add_argument("--models", nargs="+", choices=MODEL_ORDER, default=list(MODEL_ORDER))
    parser.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    parser.add_argument("--out", type=Path, default=DEFAULT_RESULTS)
    parser.add_argument("--n-jobs", type=int, default=-1)
    args = parser.parse_args(argv)

    datasets = list(SPECS) if args.dataset == "all" else [args.dataset]
    for dataset_id in datasets:
        try:
            run_dataset(dataset_id, args.data_root, args.out, tuple(args.models), n_jobs=args.n_jobs)
        except (FileNotFoundError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
