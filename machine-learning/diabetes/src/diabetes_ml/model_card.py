"""WP3: model cards for the D5 final diabetes models, generated from committed records only.

Structure after Mitchell et al. (2019), "Model Cards for Model Reporting",
Proceedings of FAT* '19, pp. 220-229, doi:10.1145/3287560.3287596.

Every number in a card is read from a committed record (frozen split, CV record,
D5 final-test record, W1 descriptive record, WP3 explanation record). This module
never opens a dataset file, never fits a model and never scores a row, so a card
cannot introduce a new result. Subgroup performance was not part of the
pre-declared D5 protocol, so the cards say it was not evaluated.

Usage (from machine-learning/diabetes):
    PYTHONPATH=src python -m diabetes_ml.model_card --dataset all
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from diabetes_ml.benchmark import DEFAULT_RESULTS, SPLIT_SEED
from diabetes_ml.datasets import SPECS, DatasetSpec
from diabetes_ml.final_eval import BASELINE, CAVEATS, git_state, record_path

REFERENCE = ("Mitchell, M. et al. (2019) 'Model Cards for Model Reporting', Proceedings of the Conference on "
             "Fairness, Accountability, and Transparency (FAT* '19), pp. 220-229. doi:10.1145/3287560.3287596")
INTENDED_USE = (
    "Research prototype for an undergraduate dissertation: comparing model families on a public dataset "
    "under a pre-declared protocol, and demonstrating a non-diagnostic web interface.",
    "Intended users: the dissertation author, supervisor and examiners.",
)
OUT_OF_SCOPE = (
    "Diagnosis, screening, triage or any decision about a real person.",
    "Use as a calibrated or validated individual risk estimate.",
    "Use on populations, measurement methods or questionnaires other than the source dataset's.",
    "Comparison of scores across the three diabetes datasets: they are different tasks with different targets.",
)
GENERAL_CAVEATS = (
    "The model learned associations in one public dataset; they are not causes.",
    "Test results come from one held-out split evaluated once (D5). The test set is now spent: any further "
    "analysis of these rows is exploratory.",
    "Performance in subgroups (age, sex, BMI) was not evaluated; the pre-declared protocol did not include it.",
    "Scores rank cases; thresholds trade recall against specificity and must not be read as a diagnosis.",
)
KEY_METRICS = ("pr_auc", "roc_auc", "brier")
POLICY_METRICS = ("recall", "specificity", "precision", "balanced_accuracy")
LABELS = {"pr_auc": "PR-AUC", "roc_auc": "ROC-AUC", "brier": "Brier", "recall": "Recall",
          "specificity": "Specificity", "precision": "Precision", "balanced_accuracy": "Balanced acc."}
TRANSFER_TOLERANCE = 0.05  # flag a recall policy that misses its development target by more than this on test


class ModelCardError(RuntimeError):
    pass


def _load(path: Path, what: str) -> dict:
    if not path.is_file():
        raise ModelCardError(f"{what} record {path} not found; a model card is built only from committed records.")
    return json.loads(path.read_text())


def load_records(results_dir: Path, dataset_id: str, seed: int = SPLIT_SEED) -> dict:
    base = Path(results_dir) / dataset_id
    final = _load(record_path(Path(results_dir), dataset_id, seed), "D5 final-test")
    records = {
        "final": final,
        "split": _load(base / f"split_seed{seed}.json", "Frozen split"),
        "shap": _load(base / f"shap_dev_seed{seed}.json", "Explanation"),
        "descriptive": _load(base / f"descriptive_dev_seed{seed}.json", "Descriptive"),
        "cv": None,
    }
    if final.get("cv_selected"):
        records["cv"] = _load(base / f"{final['cv_selected']['cv_record']}.json", "CV")
    if records["split"]["test_fingerprint"] != final["split"]["test_fingerprint"]:
        raise ModelCardError(f"{dataset_id}: D5 record does not match the frozen split.")
    if records["shap"]["d5_record"] != final["run_id"]:
        raise ModelCardError(f"{dataset_id}: explanation record was built from another D5 record.")
    return records


def _ci(m: dict, nd: int = 3) -> str:
    if m.get("point") is None:
        return "n/a"
    if m.get("lo") is None:
        return f"{m['point']:.{nd}f} (CI n/a)"
    return f"{m['point']:.{nd}f} [{m['lo']:.{nd}f}, {m['hi']:.{nd}f}]"


def _short(sha: str | None) -> str:
    return (sha or "unknown")[:10]


def build_card(spec: DatasetSpec, records: dict, generated_by: dict) -> str:
    final, shap, desc, cv = records["final"], records["shap"], records["descriptive"], records["cv"]
    by_model = {r["model"]: r for r in final["results"]}
    selected = final["cv_selected"]["model"] if final.get("cv_selected") else BASELINE
    sel = by_model[selected]
    shown = list(dict.fromkeys([selected, BASELINE]))
    caveat = CAVEATS.get(spec.id)
    overall = desc["tables"]["overall"]
    L = [f"# Model card: {spec.id} — {selected}", "",
         "**Status:** research prototype. Not a medical device; not for diagnosis or any decision about a person.", ""]
    if caveat:
        L += [f"> **Caveat:** {caveat}", ""]

    L += ["## 1. Model details", "",
          f"- **Model:** `{selected}` ({sel['role']}), scikit-learn {final['environment']['scikit_learn']}. "
          f"Hyperparameters: `{json.dumps(sel['best_params'])}`.",
          "- **Pipeline:** "
          + (f"zeros in {', '.join(spec.zero_as_missing)} treated as missing → " if spec.zero_as_missing else "")
          + "median imputation → standardisation → model; all fitted on development rows only.",
          f"- **Output:** {'probability of class 1' if sel['score_scale'] == 'probability' else 'decision value'} "
          "(a model score, not a validated risk).",
          f"- **Selection:** highest mean cross-validated PR-AUC on development rows"
          + (f" (CV record `{final['cv_selected']['cv_record']}`)." if cv else "."),
          f"- **Fitted by:** D5 run `{final['run_id']}`, code `{_short(final['git']['commit'])}`, "
          f"seed {final['split']['seed']}.", ""]
    if cv:
        L += ["| Model | CV PR-AUC (mean ± SD) |", "|---|---|"]
        for r in cv["results"]:
            if r["model"] == "dummy":
                continue
            s = r["summary"]["pr_auc"]
            mark = " **(selected)**" if r["model"] == selected else ""
            L.append(f"| {r['model']}{mark} | {s['mean']:.3f} ± {s['std']:.3f} |")
        L.append("")

    L += ["## 2. Intended use", ""] + [f"- {t}" for t in INTENDED_USE]
    L += ["", "**Out of scope:**", ""] + [f"- {t}" for t in OUT_OF_SCOPE] + [""]

    ds = final["dataset"]
    L += ["## 3. Data", "",
          f"- **Source file:** `{ds['file']}` (sha256 `{ds['sha256'][:12]}…`). Source, licence and collection: "
          f"`docs/claude/DATASET_REGISTRY.md`.",
          f"- **Target:** `{ds['target']}`, positive = 1. {spec.notes}",
          f"- **Development rows (training and selection):** {overall['n']:,}, positive share {overall['proportion']:.3f}.",
          f"- **Test rows (held out, evaluated once):** {ds['test_rows']:,}, positive share {ds['test_prevalence']:.3f}.",
          f"- **Split:** stratified, seed {records['split']['seed']}"
          + (", identical feature rows kept on one side" if records["split"]["group_duplicates"] else "")
          + f"; frozen in `{final['split']['split_file']}`.", ""]

    L += ["## 4. Test performance (D5, one time)", "",
          f"95% percentile bootstrap intervals ({sel['bootstrap']['n_boot']} resamples, "
          f"{sel['bootstrap']['resampling']} resampling).", "",
          "| Model | " + " | ".join(LABELS[k] for k in KEY_METRICS) + " | ECE |",
          "|---|" + "---|" * (len(KEY_METRICS) + 1)]
    for name in shown:
        r = by_model[name]
        m = r["policies"]["default"]["metrics"]
        ece = f"{r['calibration']['ece']:.3f}" if r.get("calibration") else "n/a (not a probability)"
        L.append(f"| {name} | " + " | ".join(_ci(m[k]) for k in KEY_METRICS) + f" | {ece} |")
    paired = [p for p in final["paired_vs_baseline"] if p["a"] == selected]
    if paired:
        L += ["", f"Paired difference `{selected}` − `{BASELINE}` on the same resamples: "
              + "; ".join(f"{LABELS[p['metric']]} {p['point']:+.3f} [{p['lo']:+.3f}, {p['hi']:+.3f}]" for p in paired)
              + ". An interval containing 0 means not distinguished by this test set."]
    L += ["", f"**Decision thresholds for `{selected}`** (chosen on development out-of-fold scores, then fixed):", "",
          "| Policy | Threshold | " + " | ".join(LABELS[k] for k in POLICY_METRICS) + " |",
          "|---|---|" + "---|" * len(POLICY_METRICS)]
    for policy, p in sel["policies"].items():
        t = "predict()" if policy == "default" else f"{p['threshold']:.3f}"
        L.append(f"| {policy} | {t} | " + " | ".join(_ci(p["metrics"][k]) for k in POLICY_METRICS) + " |")
    warnings = []
    rec = sel["policies"].get("recall_0.80")
    if rec and rec["metrics"]["recall"]["point"] < 0.80 - TRANSFER_TOLERANCE:
        warnings.append(f"The `recall_0.80` threshold reached recall {rec['metrics']['recall']['point']:.2f} on "
                        "test: the development threshold did not transfer to this test set.")
    L += [""] + [f"> ⚠ {w}" for w in warnings] + ([""] if warnings else [])

    sm = next(m for m in shap["models"] if m["model"] == selected)
    st = sm["stability"]
    L += ["## 5. What the model relies on (explanations, development rows)", "",
          f"Interventional Shapley values on the margin scale, {sm['n_explained']:,} development rows "
          f"(record `shap_dev_seed{final['split']['seed']}.json`). Stability across a second seed: rank correlation "
          f"{st['importance_rank_corr']:.2f}. These describe the model, not causes.", "",
          "| Rank | Feature | Mean \\|SHAP\\| [95% CI] | Direction ρ |", "|---|---|---|---|"]
    for f in sm["features"][:5]:
        rho = "n/a" if f["direction_rank_corr"] is None else f"{f['direction_rank_corr']:+.2f}"
        L.append(f"| {f['rank']} | {f['feature']} | {f['mean_abs_shap']:.3f} "
                 f"[{f['mean_abs_lo']:.3f}, {f['mean_abs_hi']:.3f}] | {rho} |")
    if shap.get("coding", {}).get("note"):
        L += ["", f"Coding: {shap['coding']['note']}"]
    L.append("")

    L += ["## 6. Factors and subgroups", "",
          "- Subgroup performance was **not evaluated** (not in the pre-declared D5 protocol). The test set is spent, "
          "so any subgroup analysis now would be exploratory and needs a recorded decision.",
          f"- Development-row positive shares by age and BMI band (sample description, not risk): "
          f"`descriptive_dev_seed{final['split']['seed']}.md`.", ""]

    L += ["## 7. Caveats and recommendations", ""]
    L += [f"- {t}" for t in ([caveat] if caveat else []) + list(GENERAL_CAVEATS)]
    L += ["", "## 8. Provenance", "",
          "| Record | Id / file | Code |", "|---|---|---|",
          f"| Frozen split | `{final['split']['split_file']}` | — |"]
    if cv:
        L.append(f"| Cross-validation | `{cv['run_id']}` | `{_short(cv['git']['commit'])}` |")
    L += [f"| Final test (D5) | `{final['run_id']}` | `{_short(final['git']['commit'])}` |",
          f"| Explanations | `shap_dev_seed{final['split']['seed']}.json` | `{_short(shap['git']['commit'])}` |",
          f"| Descriptive | `descriptive_dev_seed{final['split']['seed']}.json` | `{_short(desc['git']['commit'])}` |",
          f"| This card | generated {generated_by['created_utc']} | `{_short(generated_by['commit'])}`"
          f"{' (dirty)' if generated_by['dirty'] else ''} |", "", f"Card structure: {REFERENCE}.", ""]
    return "\n".join(L)


def write_card(dataset_id: str, results_dir: Path = DEFAULT_RESULTS, seed: int = SPLIT_SEED,
               spec: DatasetSpec | None = None) -> Path:
    spec = spec or SPECS[dataset_id]
    records = load_records(results_dir, spec.id, seed)
    generated = git_state() | {"created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    path = Path(results_dir) / spec.id / f"model_card_seed{seed}.md"
    path.write_text(build_card(spec, records, generated))
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WP3 model cards from committed records")
    parser.add_argument("--dataset", required=True, choices=[*SPECS, "all"])
    parser.add_argument("--out", type=Path, default=DEFAULT_RESULTS)
    args = parser.parse_args(argv)
    for dataset_id in (list(SPECS) if args.dataset == "all" else [args.dataset]):
        try:
            print(f"wrote {write_card(dataset_id, args.out)}")
        except ModelCardError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
