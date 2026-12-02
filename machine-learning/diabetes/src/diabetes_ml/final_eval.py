"""D5: one-time evaluation of the diabetes models on the frozen final test rows.

Pre-registered protocol (committed before any test row is scored)
-----------------------------------------------------------------
For each dataset separately (results are never pooled or ranked across datasets):

1. Load the registered file (SHA-256 checked) and rebuild the dev/test split with
   seed 20261130. Refuse to continue unless it matches the frozen split record
   (test fingerprint and file checksum). The split record is never (re)written here.
2. Refuse to continue if a final-test record already exists (write-once), or if the
   code is not committed (provenance), unless explicitly overridden in tests.
3. DEVELOPMENT ROWS ONLY, for every model family of the benchmark:
   a. hyperparameters: the same group-aware inner-CV grid search the nested CV
      evaluated (PR-AUC, inner folds and grids per dataset as in ``benchmark``),
      run once on all development rows, then refit on all development rows;
   b. thresholds for ``max_f1`` and ``recall_0.80``: chosen from out-of-fold scores
      on development rows (same inner CV), exactly as in the CV (decision #17).
   No test row exists in memory during this step.
4. Only after every model and threshold is fixed: score the test rows once.
5. Report, per model: metrics at the default decision rule and at each threshold
   policy, each with a 95% percentile bootstrap interval (2000 resamples, seed
   20261201, cluster resampling over duplicate groups where the dataset is grouped);
   expected calibration error on test for probability models (no recalibration,
   decision #19).
6. Predeclared paired comparisons on the same resamples: every learned model minus
   logistic regression (the transparent baseline), on PR-AUC and ROC-AUC.
   Descriptive only, no multiplicity correction; an interval containing 0 means
   "not distinguished by this test set", not "equivalent".
7. The CV-selected model (highest mean CV PR-AUC in the pinned CV record) is named
   in the report. Selection used development data only; test scores never select.

Pima's test rows were inspected in Experiment 0, so its results carry a caveat and
are not confirmatory (decision #20). CDC and Early Stage are the primary evidence.
Scores are model outputs, not calibrated clinical risk.

Usage (from machine-learning/diabetes):
    PYTHONPATH=src python -m diabetes_ml.final_eval --dataset all --n-jobs 3
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import platform
import subprocess
import sys
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.model_selection import GridSearchCV
from sklearn.pipeline import Pipeline

from diabetes_ml import __version__
from diabetes_ml.benchmark import (
    CV_CONFIGS,
    DEFAULT_DATA_ROOT,
    DEFAULT_RESULTS,
    ML_ROOT,
    SELECTION_SCORING,
    SPLIT_SEED,
    CVConfig,
    _jsonable,
    _scores,
    training_oof_scores,
)
from diabetes_ml.bootstrap import DEFAULT_N_BOOT, bootstrap_ci, paired_difference
from diabetes_ml.datasets import SPECS, DatasetSpec, load_dataset
from diabetes_ml.metrics import THRESHOLD_POLICIES, binary_metrics, calibration_summary, select_threshold
from diabetes_ml.models import MODEL_ORDER, get_families
from diabetes_ml.preprocessing import build_preprocessor
from diabetes_ml.splits import dev_test_split, fingerprint, inner_cv, make_groups

# CV records the final configuration is based on (development data only, clean commit 24da767).
CV_RECORDS = {
    "pima": "pima-20261130T174204Z",
    "early_stage": "early_stage-20261130T174324Z",
    "cdc_binary": "cdc_binary-20261130T174522Z",
}
BASELINE = "logreg"
PAIRED_METRICS = ("pr_auc", "roc_auc")
CAVEATS = {
    "pima": "Test rows were inspected in Experiment 0 (decision #20); not confirmatory evidence.",
}
STATUS = "FINAL TEST (one-time, D5). Research prototype; scores are not clinical risk."


class FinalEvalError(RuntimeError):
    pass


def record_path(out_dir: Path, dataset_id: str, seed: int = SPLIT_SEED) -> Path:
    return out_dir / dataset_id / f"final_test_seed{seed}.json"


def git_state(root: Path = ML_ROOT) -> dict:
    """Commit and dirty flag; new untracked package code (``root/src``) counts as dirty.

    ``root`` is the diabetes package directory (``ML_ROOT``).
    """
    def run(*args):
        try:
            return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return None
    tracked = run("status", "--porcelain", "--untracked-files=no")
    new_code = run("status", "--porcelain", "--untracked-files=all", "--", str(root / "src"))
    dirty = None if tracked is None or new_code is None else bool(tracked or new_code)
    return {"commit": run("rev-parse", "HEAD"), "dirty": dirty}


def default_threshold(model) -> float:
    """Threshold equivalent to ``model.predict`` under the rule ``score >= t``.

    predict() is positive only when P(1) > 0.5 (probabilities) or decision > 0 (SVM).
    """
    edge = 0.5 if hasattr(model, "predict_proba") else 0.0
    return float(np.nextafter(edge, np.inf))


def verify_split(out_dir: Path, spec: DatasetSpec, seed: int, test_idx, file_sha: str) -> dict:
    path = out_dir / spec.id / f"split_seed{seed}.json"
    if not path.is_file():
        raise FinalEvalError(f"{spec.id}: frozen split {path} not found; D5 never creates a split.")
    frozen = json.loads(path.read_text())
    if frozen["dataset_sha256"] != file_sha or frozen["test_fingerprint"] != fingerprint(test_idx):
        raise FinalEvalError(f"{spec.id}: data or split does not match the frozen record {path}. Refusing.")
    return {k: frozen[k] for k in ("seed", "n_dev", "n_test", "dev_fingerprint", "test_fingerprint",
                                   "group_duplicates")} | {"split_file": path.name}


def cv_selected(out_dir: Path, dataset_id: str, run_id: str | None) -> dict | None:
    if run_id is None:
        return None
    path = out_dir / dataset_id / f"{run_id}.json"
    if not path.is_file():
        raise FinalEvalError(f"{dataset_id}: pinned CV record {path} not found.")
    report = json.loads(path.read_text())
    means = {r["model"]: r["summary"]["pr_auc"]["mean"] for r in report["results"] if r["model"] != "dummy"}
    best = max(means, key=means.get)
    return {"cv_record": run_id, "model": best, "cv_pr_auc_mean": means[best], "cv_pr_auc_by_model": means}


def fit_final(family, spec: DatasetSpec, X_dev, y_dev, g_dev, cfg: CVConfig, seed: int, n_jobs: int) -> dict:
    """Select, refit and fix thresholds on DEVELOPMENT rows only."""
    start = time.perf_counter()
    pipe = Pipeline([("preprocess", build_preprocessor(spec.zero_as_missing)), ("model", family.build(seed))])
    if family.grid:
        search = GridSearchCV(pipe, {f"model__{k}": v for k, v in family.grid.items()},
                              scoring=SELECTION_SCORING, cv=inner_cv(seed, cfg.inner_splits), n_jobs=n_jobs,
                              refit=True, error_score="raise")
        search.fit(X_dev, y_dev, groups=g_dev)
        model, best = search.best_estimator_, {k.removeprefix("model__"): v for k, v in search.best_params_.items()}
        inner_score = float(search.best_score_)
    else:
        model, best, inner_score = pipe.fit(X_dev, y_dev), {}, None
    oof = training_oof_scores(model, X_dev, y_dev, g_dev, cfg, seed, n_jobs)
    thresholds = {"default": default_threshold(model)}
    thresholds |= {p: select_threshold(y_dev, oof, p) for p in THRESHOLD_POLICIES}
    return {"name": family.name, "role": family.role, "model": model, "best_params": _jsonable(best),
            "inner_cv_pr_auc": inner_score, "thresholds": thresholds,
            "fit_seconds": round(time.perf_counter() - start, 2)}


def score_test(fitted: dict, X_test, y_test, g_test, n_boot: int) -> tuple[dict, np.ndarray, np.ndarray | None]:
    model = fitted["model"]
    scores, proba = _scores(model, X_test)
    out = {"model": fitted["name"], "role": fitted["role"], "best_params": fitted["best_params"],
           "inner_cv_pr_auc": fitted["inner_cv_pr_auc"], "fit_seconds": fitted["fit_seconds"],
           "score_scale": "probability" if proba is not None else "decision_function",
           "thresholds": fitted["thresholds"], "policies": {}}
    for policy, t in fitted["thresholds"].items():
        point = binary_metrics(y_test, (scores >= t).astype(int), scores, proba)
        ci = bootstrap_ci(y_test, scores, t, proba=proba, groups=g_test, n_boot=n_boot)
        out["policies"][policy] = {"threshold": t, "confusion_matrix": point["confusion_matrix"],
                                   "metrics": ci["metrics"]}
        out["bootstrap"] = ci["config"]
    out["calibration"] = calibration_summary(y_test, proba) if proba is not None else None
    return out, scores, proba


def run_dataset(
    dataset_id: str,
    data_root: Path = DEFAULT_DATA_ROOT,
    out_dir: Path = DEFAULT_RESULTS,
    models: tuple[str, ...] = MODEL_ORDER,
    seed: int = SPLIT_SEED,
    n_jobs: int = 2,
    n_boot: int = DEFAULT_N_BOOT,
    spec: DatasetSpec | None = None,
    cfg: CVConfig | None = None,
    cv_record: str | None = "pinned",
    require_clean: bool = True,
    log=print,
) -> Path:
    spec = spec or SPECS[dataset_id]
    cfg = cfg or CV_CONFIGS[dataset_id]
    target = record_path(out_dir, spec.id, seed)
    if target.exists():
        raise FinalEvalError(f"{spec.id}: final test record {target} already exists. D5 runs once.")
    git = git_state()
    if require_clean and git["dirty"] is not False:
        raise FinalEvalError("Code is not committed (or git is unavailable); commit before the one-time test.")
    selected = cv_selected(out_dir, spec.id, CV_RECORDS.get(spec.id) if cv_record == "pinned" else cv_record)

    X, y, file_sha = load_dataset(spec, data_root)
    groups = make_groups(X, spec.group_duplicates)
    dev_idx, test_idx = dev_test_split(y, groups, seed)
    split_info = verify_split(out_dir, spec, seed, test_idx, file_sha)

    # Step 3: development rows only. The test rows are kept aside as positions.
    X_dev, y_dev, g_dev = X.iloc[dev_idx].reset_index(drop=True), y.iloc[dev_idx].reset_index(drop=True), groups[dev_idx]
    families = get_families(cfg.large)
    started = datetime.now(timezone.utc)
    fitted = []
    for name in models:
        log(f"[{spec.id}] fit {name} on {len(y_dev)} development rows …")
        fitted.append(fit_final(families[name], spec, X_dev, y_dev, g_dev, cfg, seed, n_jobs))
    del X_dev, y_dev, g_dev

    # Step 4: every model and threshold is fixed; score the test rows once.
    X_test, y_test = X.iloc[test_idx].reset_index(drop=True), y.iloc[test_idx].to_numpy()
    g_test = groups[test_idx] if spec.group_duplicates else None
    del X, y, groups
    results, all_scores = [], {}
    for f in fitted:
        log(f"[{spec.id}] score {f['name']} on {len(y_test)} test rows")
        res, scores, proba = score_test(f, X_test, y_test, g_test, n_boot)
        results.append(res)
        all_scores[f["name"]] = (scores, proba, f["thresholds"])

    paired = []
    if BASELINE in all_scores:
        sb, pb, tb = all_scores[BASELINE]
        for name, (sa, pa, ta) in all_scores.items():
            if name in (BASELINE, "dummy"):
                continue
            for metric in PAIRED_METRICS:
                d = paired_difference(y_test, sa, ta["default"], sb, tb["default"], metric=metric,
                                      proba_a=pa, proba_b=pb, groups=g_test, n_boot=n_boot)
                paired.append({"a": name, "b": BASELINE} | {k: v for k, v in d.items() if k != "config"})

    report = {
        "run_id": f"{spec.id}-final-{started:%Y%m%dT%H%M%SZ}",
        "status": STATUS,
        "caveat": CAVEATS.get(spec.id),
        "started_utc": started.isoformat(timespec="seconds"),
        "finished_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "git": git,
        "environment": {"python": platform.python_version(), "platform": platform.platform(),
                        "scikit_learn": sklearn.__version__, "numpy": np.__version__, "pandas": pd.__version__,
                        "joblib": joblib.__version__, "diabetes_ml": __version__},
        "dataset": {"id": spec.id, "file": spec.relative_path, "sha256": file_sha, "target": spec.target,
                    "positive_label": "1", "test_rows": int(len(y_test)), "test_prevalence": float(y_test.mean()),
                    "test_groups": int(len(np.unique(g_test))) if g_test is not None else int(len(y_test))},
        "split": split_info,
        "protocol": asdict(cfg) | {"seed": seed, "selection_scoring": SELECTION_SCORING,
                                   "threshold_policies": ["default", *THRESHOLD_POLICIES],
                                   "default_rule": "model.predict (P(1) > 0.5, or SVM decision > 0)",
                                   "threshold_selection": "out-of-fold scores on all development rows (inner CV)",
                                   "paired_baseline": BASELINE, "paired_metrics": list(PAIRED_METRICS),
                                   "recalibration": None},
        "cv_selected": selected,
        "results": results,
        "paired_vs_baseline": paired,
        "test_scores_file": target.with_name(f"final_test_scores_seed{seed}.csv.gz").name,
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    _write_scores(target.with_name(report["test_scores_file"]), test_idx, y_test, all_scores)
    target.write_text(json.dumps(_jsonable(report), indent=1) + "\n")
    target.with_suffix(".md").write_text(markdown_summary(report))
    log(f"[{spec.id}] wrote {target}")
    return target


def _write_scores(path: Path, test_idx, y_test, all_scores: dict) -> None:
    """Per-row test scores (original row index), so later analyses never re-score the test set."""
    names = list(all_scores)
    with gzip.open(path, "wt", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["row_index", "y", *names])
        for i, (row, label) in enumerate(zip(test_idx, y_test)):
            writer.writerow([int(row), int(label), *(f"{all_scores[n][0][i]:.6g}" for n in names)])


def _threshold_label(policy: str, threshold: float, score_scale: str) -> str:
    """The default rule is shown as predict() states it, not as its float equivalent."""
    if policy == "default":
        return "> 0.5 (predict)" if score_scale == "probability" else "> 0 (predict)"
    return f"{threshold:.4g}"


def markdown_summary(report: dict) -> str:
    def ci(m):
        if m["point"] is None:
            return "n/a"
        if m["lo"] is None:
            return f"{m['point']:.3f} (CI n/a)"
        return f"{m['point']:.3f} [{m['lo']:.3f}, {m['hi']:.3f}]"

    d, s = report["dataset"], report["split"]
    lines = [f"# Final test {report['run_id']}", "", f"**Status:** {report['status']}", ""]
    if report["caveat"]:
        lines += [f"**Caveat:** {report['caveat']}", ""]
    sel = report["cv_selected"]
    lines += [
        f"- Dataset `{d['id']}` (sha256 `{d['sha256'][:12]}…`), test rows {d['test_rows']} "
        f"({d['test_groups']} resampling units), prevalence {d['test_prevalence']:.3f}; "
        f"split fingerprint `{s['test_fingerprint'][:12]}…` verified",
        f"- Code `{(report['git']['commit'] or 'unknown')[:10]}`{' (dirty)' if report['git']['dirty'] else ''}; "
        f"95% percentile bootstrap, {report['results'][0]['bootstrap']['n_boot']} resamples "
        f"({report['results'][0]['bootstrap']['resampling']})",
    ]
    if sel:
        lines.append(f"- CV-selected model (development data, `{sel['cv_record']}`): **{sel['model']}**")
    lines += ["", "## Ranking metrics (threshold-free)", "",
              "| Model | PR-AUC | ROC-AUC | Brier | ECE |", "|---|---|---|---|---|"]
    for r in report["results"]:
        m = r["policies"]["default"]["metrics"]
        ece = f"{r['calibration']['ece']:.3f}" if r["calibration"] else "n/a"
        lines.append(f"| {r['model']} | {ci(m['pr_auc'])} | {ci(m['roc_auc'])} | {ci(m['brier'])} | {ece} |")
    for policy in report["protocol"]["threshold_policies"]:
        lines += ["", f"## Threshold policy `{policy}`", "",
                  "| Model | Threshold | Recall | Specificity | Precision | F1 | Balanced acc. | Confusion `[[TN, FP], [FN, TP]]` |",
                  "|---|---|---|---|---|---|---|---|"]
        for r in report["results"]:
            p = r["policies"][policy]
            m = p["metrics"]
            lines.append(f"| {r['model']} | {_threshold_label(policy, p['threshold'], r['score_scale'])} | " + " | ".join(
                ci(m[k]) for k in ("recall", "specificity", "precision", "f1", "balanced_accuracy"))
                + f" | `{p['confusion_matrix']}` |")
    if report["paired_vs_baseline"]:
        lines += ["", f"## Paired differences vs `{report['protocol']['paired_baseline']}` (same resamples)", "",
                  "Interval containing 0: not distinguished by this test set (not proof of equivalence). "
                  "Descriptive; no multiplicity correction.", "",
                  "| Model | Metric | Difference [95% CI] |", "|---|---|---|"]
        for p in report["paired_vs_baseline"]:
            lines.append(f"| {p['a']} | {p['metric']} | {ci(p)} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="D5: one-time final test evaluation (diabetes)")
    parser.add_argument("--dataset", required=True, choices=[*SPECS, "all"])
    parser.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    parser.add_argument("--out", type=Path, default=DEFAULT_RESULTS)
    parser.add_argument("--n-jobs", type=int, default=2)
    args = parser.parse_args(argv)
    for dataset_id in (list(SPECS) if args.dataset == "all" else [args.dataset]):
        try:
            run_dataset(dataset_id, args.data_root, args.out, n_jobs=args.n_jobs)
        except (FinalEvalError, FileNotFoundError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
