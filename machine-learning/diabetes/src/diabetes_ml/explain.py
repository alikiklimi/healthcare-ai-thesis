"""WP3: SHAP-style explanations of the D5 final models, on DEVELOPMENT rows only.

Pre-declared method (decision #39; fixed before any explanation was produced)
------------------------------------------------------------------------------
For each dataset separately:

1. Models: the CV-selected model named in the D5 record and the logistic
   regression baseline (Pima: logistic regression only, as it was selected).
   Each is rebuilt with the hyperparameters recorded by D5 and refit on all
   development rows with the D5 seed, exactly as D5 fitted it. No tuning here.
2. Rows: the frozen split is verified; only development rows are loaded into the
   explanation. Test rows are never explained or scored.
3. Quantity explained: the model's ranking score on the margin scale (log-odds
   for logistic regression and gradient boosting, decision value for the SVM,
   logit of P(1) otherwise). Not a probability and not clinical risk.
4. Estimator: interventional Shapley values by permutation sampling
   (Strumbelj & Kononenko, 2014), with antithetic permutation pairs. Each
   permutation uses the whole background set, so the values of a row add up
   exactly to its score minus the background mean, and are exact for additive
   models. Background: 100 development rows; explained: up to 1000 development
   rows; 16 permutations per row; seed 20261203. Implemented here with numpy
   instead of the ``shap`` package so the pinned environment is unchanged.
5. Reported per feature (aggregates only, never per-row values):
   mean |SHAP| with a 95% bootstrap interval over explained rows (1000
   resamples), mean SHAP, and the rank correlation between the feature value
   and its SHAP value (direction). Stability: a second run with different
   permutation and background seeds; the rank correlation of the two
   importance orderings is reported.

Limits stated in every report: explanations describe what the model uses, not
causes; with correlated features the credit can be split between them or given to
unrealistic combinations; values are computed on the rows the model was fitted
on.

Usage (from machine-learning/diabetes):
    PYTHONPATH=src python -m diabetes_ml.explain --dataset all
"""
from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.pipeline import Pipeline

from diabetes_ml import __version__
from diabetes_ml.benchmark import CV_CONFIGS, DEFAULT_DATA_ROOT, DEFAULT_RESULTS, SPLIT_SEED, _jsonable
from diabetes_ml.datasets import SPECS, DatasetSpec, load_dataset
from diabetes_ml.final_eval import BASELINE, CAVEATS, FinalEvalError, git_state, record_path, verify_split
from diabetes_ml.models import get_families
from diabetes_ml.preprocessing import build_preprocessor
from diabetes_ml.splits import dev_test_split, make_groups

SHAP_SEED = 20261203
N_BACKGROUND = 100
N_EXPLAIN = 1000
N_PERM = 16
N_BOOT = 1000
STATUS = ("EXPLANATIONS (WP3, decision #39), development rows only. They describe what the model uses, "
          "not causes or clinical risk. Research prototype.")
LIMITS = (
    "Explains the model's score on the margin (log-odds) scale, not disease risk.",
    "Associations the model uses, not causes.",
    "Features are varied independently of each other (interventional values). With correlated features "
    "the credit can be split between them or given to unrealistic combinations.",
    "Computed on development rows, which the model was fitted on. They describe the model, not its test performance.",
    "Sampling estimate; stability across seeds is reported.",
)


def permutation_shap(f, X_explain: np.ndarray, X_background: np.ndarray, n_perm: int = N_PERM,
                     seed: int = SHAP_SEED) -> tuple[np.ndarray, float]:
    """Interventional Shapley values by antithetic permutation sampling.

    ``f`` maps an (m, d) array to m scores. Returns (phi of shape (n, d), base value),
    where base = mean f(background) and each row of phi sums to f(x) - base.
    """
    if n_perm < 2 or n_perm % 2:
        raise ValueError("n_perm must be a positive even number (antithetic pairs)")
    X_explain = np.asarray(X_explain, dtype=float)
    bg = np.asarray(X_background, dtype=float)
    n, d = X_explain.shape
    B = len(bg)
    rng = np.random.default_rng(seed)
    base = float(np.mean(f(bg)))
    steps = np.arange(d + 1)[:, None]
    phi = np.zeros((n, d))
    for i in range(n):
        orders = []
        for _ in range(n_perm // 2):
            o = rng.permutation(d)
            orders += [o, o[::-1]]
        # For order o, coalition k holds the first k features of o set to x, the rest from the background.
        masks = np.stack([steps > np.argsort(o)[None, :] for o in orders])  # (P, d+1, d)
        Z = np.where(masks[:, :, None, :], X_explain[i], bg[None, None])     # (P, d+1, B, d)
        vals = f(Z.reshape(-1, d)).reshape(n_perm, d + 1, B).mean(axis=2)
        for o, v in zip(orders, vals):
            phi[i, o] += np.diff(v)
    return phi / n_perm, base


def margin_function(model, columns):
    """Score on the margin scale, from a numpy array with the training column order."""
    def f(Z):
        X = pd.DataFrame(Z, columns=columns)
        if hasattr(model, "decision_function"):
            return np.asarray(model.decision_function(X), dtype=float)
        p = model.predict_proba(X)[:, list(model.classes_).index(1)]
        p = np.clip(p, 1e-12, 1 - 1e-12)
        return np.log(p / (1 - p))
    return f


def _rank_corr(a, b) -> float | None:
    a, b = pd.Series(a), pd.Series(b)
    if a.nunique() < 2 or b.nunique() < 2:
        return None
    return float(a.rank().corr(b.rank()))


def _boot_mean_ci(x: np.ndarray, seed: int, n_boot: int = N_BOOT) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    means = x[rng.integers(0, len(x), (n_boot, len(x)))].mean(axis=1)
    lo, hi = np.quantile(means, [0.025, 0.975])
    return float(lo), float(hi)


def summarise(phi: np.ndarray, X: np.ndarray, features, seed: int = SHAP_SEED) -> list[dict]:
    mean_abs = np.abs(phi).mean(axis=0)
    order = np.argsort(-mean_abs, kind="stable")
    out = []
    for rank, j in enumerate(order, start=1):
        lo, hi = _boot_mean_ci(np.abs(phi[:, j]), seed + j)
        out.append({"rank": rank, "feature": features[j], "mean_abs_shap": float(mean_abs[j]),
                    "mean_abs_lo": lo, "mean_abs_hi": hi, "mean_shap": float(phi[:, j].mean()),
                    "direction_rank_corr": _rank_corr(X[:, j], phi[:, j])})
    return out


def rebuild(spec: DatasetSpec, name: str, best_params: dict, seed: int, large: bool) -> Pipeline:
    family = get_families(large)[name]
    pipe = Pipeline([("preprocess", build_preprocessor(spec.zero_as_missing)), ("model", family.build(seed))])
    params = {f"model__{k}": tuple(v) if isinstance(v, list) else v for k, v in best_params.items()}
    return pipe.set_params(**params)


def explain_model(model, X_dev: pd.DataFrame, n_explain: int, n_background: int, n_perm: int, seed: int) -> dict:
    features = list(X_dev.columns)
    rng = np.random.default_rng(seed)
    explain_idx = np.sort(rng.choice(len(X_dev), min(n_explain, len(X_dev)), replace=False))
    bg_idx = rng.choice(len(X_dev), min(n_background, len(X_dev)), replace=False)
    Xe, Xb = X_dev.to_numpy()[explain_idx], X_dev.to_numpy()[bg_idx]
    f = margin_function(model, features)
    start = time.perf_counter()
    phi, base = permutation_shap(f, Xe, Xb, n_perm, seed)
    seconds = time.perf_counter() - start
    additivity = float(np.max(np.abs(phi.sum(axis=1) - (f(Xe) - base))))

    # Stability: different permutations AND a different background sample.
    rng2 = np.random.default_rng(seed + 1)
    Xb2 = X_dev.to_numpy()[rng2.choice(len(X_dev), min(n_background, len(X_dev)), replace=False)]
    phi2, _ = permutation_shap(f, Xe, Xb2, n_perm, seed + 1)
    imp1, imp2 = np.abs(phi).mean(axis=0), np.abs(phi2).mean(axis=0)
    return {"n_explained": int(len(Xe)), "n_background": int(len(Xb)), "n_perm": n_perm,
            "base_value": base, "max_additivity_error": additivity, "seconds": round(seconds, 1),
            "features": summarise(phi, Xe, features, seed),
            "stability": {"second_seed": seed + 1, "importance_rank_corr": _rank_corr(imp1, imp2),
                          "top5_same_set": set(np.argsort(-imp1)[:5]) == set(np.argsort(-imp2)[:5]),
                          "max_abs_importance_change": float(np.max(np.abs(imp1 - imp2)))}}


CODING_NOTES = {
    "pima": "Numeric measurements; 0 in Glucose, BloodPressure, SkinThickness, Insulin and BMI means not measured "
            "and is imputed inside the model.",
    "cdc_binary": "Verified against the BRFSS 2015 codebook and UCI metadata (DATASET_REGISTRY.md): binary "
                  "features 0 = no, 1 = yes; Sex 0 = female, 1 = male; GenHlth 1 = excellent ... 5 = poor (higher = "
                  "worse self-rated health); MentHlth/PhysHlth = days not good in the past 30 (0-30); Education "
                  "1-6 and Income 1-8 (higher = more); Age = _AGEG5YR codes 1-13 (18-24 ... 80+).",
}


def coding(spec: DatasetSpec) -> dict:
    """How feature values were coded, so a direction can be read correctly."""
    groups: dict[str, list[str]] = {}
    for col, mapping in spec.value_maps.items():
        if col != spec.target:
            groups.setdefault(", ".join(f"{k} = {v}" for k, v in mapping.items()), []).append(col)
    return {"mapped": [{"values": k, "features": v} for k, v in groups.items()], "note": CODING_NOTES.get(spec.id)}


def run_dataset(dataset_id: str, data_root: Path = DEFAULT_DATA_ROOT, out_dir: Path = DEFAULT_RESULTS,
                seed: int = SPLIT_SEED, spec: DatasetSpec | None = None, large: bool | None = None,
                n_explain: int = N_EXPLAIN, n_background: int = N_BACKGROUND, n_perm: int = N_PERM,
                shap_seed: int = SHAP_SEED, require_clean: bool = True, log=print) -> Path:
    spec = spec or SPECS[dataset_id]
    large = CV_CONFIGS[spec.id].large if large is None else large
    git = git_state()
    if require_clean and git["dirty"] is not False:
        raise FinalEvalError("Code is not committed (or git is unavailable); commit before producing records.")
    d5_path = record_path(out_dir, spec.id, seed)
    if not d5_path.is_file():
        raise FinalEvalError(f"{spec.id}: D5 record {d5_path} not found; explanations use the D5 models.")
    d5 = json.loads(d5_path.read_text())
    params = {r["model"]: r["best_params"] for r in d5["results"]}
    selected = d5["cv_selected"]["model"] if d5.get("cv_selected") else BASELINE
    names = list(dict.fromkeys([selected, BASELINE]))

    X, y, file_sha = load_dataset(spec, data_root)
    groups = make_groups(X, spec.group_duplicates)
    dev_idx, test_idx = dev_test_split(y, groups, seed)
    split_info = verify_split(out_dir, spec, seed, test_idx, file_sha)
    X_dev, y_dev = X.iloc[dev_idx].reset_index(drop=True), y.iloc[dev_idx].reset_index(drop=True)
    del X, y, groups  # test rows are never explained

    models = []
    for name in names:
        log(f"[{spec.id}] refit {name} on {len(y_dev)} development rows, explain …")
        model = rebuild(spec, name, params[name], seed, large).fit(X_dev, y_dev)
        models.append({"model": name, "role": "CV-selected" if name == selected else "baseline",
                       "best_params": params[name]} | explain_model(model, X_dev, n_explain, n_background,
                                                                    n_perm, shap_seed))
    report = {
        "status": STATUS, "caveat": CAVEATS.get(spec.id), "limits": list(LIMITS),
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "git": git,
        "environment": {"python": platform.python_version(), "scikit_learn": sklearn.__version__,
                        "numpy": np.__version__, "pandas": pd.__version__, "diabetes_ml": __version__},
        "dataset": {"id": spec.id, "file": spec.relative_path, "sha256": file_sha, "target": spec.target,
                    "rows": "development only", "development_rows": int(len(y_dev))},
        "split": split_info,
        "d5_record": d5.get("run_id"),
        "coding": coding(spec),
        "method": {"estimator": "interventional Shapley values, antithetic permutation sampling, full background",
                   "score_scale": "margin (log-odds / decision value)", "n_perm": n_perm,
                   "n_background": n_background, "n_explain_max": n_explain, "seed": shap_seed,
                   "bootstrap_resamples": N_BOOT, "per_row_values_saved": False},
        "models": models,
    }
    path = out_dir / spec.id / f"shap_dev_seed{seed}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(_jsonable(report), indent=1) + "\n")
    path.with_suffix(".md").write_text(markdown_summary(report))
    log(f"[{spec.id}] wrote {path}")
    return path


def _fmt(x, nd=3):
    return "n/a" if x is None else f"{x:+.{nd}f}"


def markdown_summary(report: dict) -> str:
    ds = report["dataset"]
    lines = [f"# Model explanations (SHAP-style): {ds['id']}", "", f"**Status:** {report['status']}", ""]
    if report["caveat"]:
        lines += [f"**Caveat:** {report['caveat']}", ""]
    m = report["method"]
    lines += [f"- Data `{ds['file']}` (sha256 `{ds['sha256'][:12]}…`), {ds['development_rows']:,} development rows; "
              f"test rows not used. D5 record `{report['d5_record']}`.",
              f"- Code `{(report['git']['commit'] or 'unknown')[:10]}`{' (dirty)' if report['git']['dirty'] else ''}",
              f"- Method: {m['estimator']}; {m['n_perm']} permutations per row, {m['n_background']} background rows, "
              f"seed {m['seed']}. Per-row values are not saved.", "", "**Limits:**", ""]
    lines += [f"- {t}" for t in report["limits"]]
    c = report["coding"]
    lines += ["", "**Coding** (needed to read a direction):", ""]
    lines += [f"- {', '.join(g['features'])}: {g['values']}" for g in c["mapped"]]
    if c["note"]:
        lines.append(f"- {c['note']}")
    for r in report["models"]:
        s = r["stability"]
        lines += ["", f"## {r['model']} ({r['role']})", "",
                  f"{r['n_explained']:,} rows explained; base value (mean score on background) {r['base_value']:+.3f}; "
                  f"additivity error ≤ {r['max_additivity_error']:.1e}. Stability (second seed and background): "
                  f"importance rank correlation {_fmt(s['importance_rank_corr'], 2)}, "
                  f"same top 5: {'yes' if s['top5_same_set'] else 'no'}.", "",
                  "| Rank | Feature | Mean \\|SHAP\\| [95% CI] | Mean SHAP | Direction ρ (value vs SHAP) |",
                  "|---|---|---|---|---|"]
        for f in r["features"]:
            lines.append(f"| {f['rank']} | {f['feature']} | {f['mean_abs_shap']:.3f} "
                         f"[{f['mean_abs_lo']:.3f}, {f['mean_abs_hi']:.3f}] | {_fmt(f['mean_shap'])} | "
                         f"{_fmt(f['direction_rank_corr'], 2)} |")
    lines += ["", "Direction ρ > 0: higher feature values push the score up for these rows; it is a summary of the "
              "model, not an effect estimate."]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WP3 SHAP-style explanations (development rows only)")
    parser.add_argument("--dataset", required=True, choices=[*SPECS, "all"])
    parser.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    parser.add_argument("--out", type=Path, default=DEFAULT_RESULTS)
    args = parser.parse_args(argv)
    for dataset_id in (list(SPECS) if args.dataset == "all" else [args.dataset]):
        try:
            run_dataset(dataset_id, args.data_root, args.out)
        except (FinalEvalError, FileNotFoundError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
