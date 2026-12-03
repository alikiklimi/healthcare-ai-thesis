"""WP4: exports for the app (decision #40).

1. ``params``: the D5 Pima logistic regression as plain JSON parameters for the
   API and the static demo. The model is rebuilt with the D5 hyperparameters and
   refit on DEVELOPMENT rows (frozen split verified), exactly as D5 fitted it.
   The JSON holds fitted parameters (model weights): it is written to git-ignored
   locations only and must not be committed. Before writing, the exported
   formula is checked against scikit-learn's own scores on the development rows.
   No pickle/joblib file is produced or loaded.
2. ``summary``: aggregate D5 results, thresholds and top explanation features for
   all three datasets, read only from committed records (via ``model_card``). It
   contains no fitted parameters and no rows, and is committed for the app.

Usage (from machine-learning/diabetes):
    PYTHONPATH=src python -m diabetes_ml.export_app params \\
        --out ../../backend/models/pima_d5_logreg.json --out ../../frontend/public/models/pima-d5-lr.json
    PYTHONPATH=src python -m diabetes_ml.export_app summary
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

from diabetes_ml.benchmark import DEFAULT_DATA_ROOT, DEFAULT_RESULTS, ML_ROOT, SPLIT_SEED
from diabetes_ml.datasets import SPECS, load_dataset
from diabetes_ml.explain import rebuild
from diabetes_ml.final_eval import BASELINE, CAVEATS, FinalEvalError, git_state, record_path, verify_split
from diabetes_ml.model_card import load_records
from diabetes_ml.splits import dev_test_split, make_groups

REPO_ROOT = ML_ROOT.parents[1]
DEFAULT_SUMMARY = REPO_ROOT / "frontend" / "src" / "results" / "diabetesResults.json"
DATASET_ORDER = ("cdc_binary", "early_stage", "pima")
TITLES = {
    "cdc_binary": "CDC BRFSS 2015 health indicators",
    "early_stage": "Early Stage Diabetes Risk Prediction",
    "pima": "Pima Indians Diabetes",
}
ROLES = {
    "cdc_binary": "Primary evidence: large survey dataset.",
    "early_stage": "Secondary evidence: small symptom questionnaire with many duplicate rows.",
    "pima": "Not confirmatory: its test rows were seen in Experiment 0.",
}
PARITY_TOLERANCE = 1e-9
SUMMARY_STATUS = ("Aggregate results from committed records (D5 one-time test; explanations on development rows). "
                  "Research prototype; not for medical use.")

# Greek versions of every sentence the app shows from this summary (DRAFT: Alice reviews the
# medical/statistical wording, docs/TRANSLATION_REVIEW.md). Keyed by the English text, so a new or
# changed English sentence without a Greek version fails loudly instead of shipping half-translated.
EL = {
    SUMMARY_STATUS: "Συγκεντρωτικά αποτελέσματα από τις αποθηκευμένες εγγραφές (μία και μοναδική αξιολόγηση D5· "
                    "επεξηγήσεις στις γραμμές ανάπτυξης). Ερευνητικό πρωτότυπο· όχι για ιατρική χρήση.",
    TITLES["cdc_binary"]: "Δείκτες υγείας CDC BRFSS 2015",
    TITLES["early_stage"]: "Πρόβλεψη κινδύνου διαβήτη σε πρώιμο στάδιο (Early Stage)",
    TITLES["pima"]: "Διαβήτης στους Ινδιάνους Pima",
    ROLES["cdc_binary"]: "Κύρια τεκμηρίωση: μεγάλο σύνολο δεδομένων έρευνας υγείας (survey).",
    ROLES["early_stage"]: "Δευτερεύουσα τεκμηρίωση: μικρό ερωτηματολόγιο συμπτωμάτων με πολλές διπλότυπες γραμμές.",
    ROLES["pima"]: "Όχι επιβεβαιωτικό: οι γραμμές ελέγχου του είχαν χρησιμοποιηθεί στο Experiment 0.",
    "Test rows were inspected in Experiment 0 (decision #20); not confirmatory evidence.":
        "Οι γραμμές ελέγχου εξετάστηκαν στο Experiment 0 (απόφαση #20)· δεν αποτελούν επιβεβαιωτική τεκμηρίωση.",
    "Numeric measurements; 0 in Glucose, BloodPressure, SkinThickness, Insulin and BMI means not measured and is "
    "imputed inside the model.":
        "Αριθμητικές μετρήσεις· το 0 στα Glucose, BloodPressure, SkinThickness, Insulin και BMI σημαίνει ότι η τιμή "
        "δεν μετρήθηκε και συμπληρώνεται (imputation) μέσα στο μοντέλο.",
    "Verified against the BRFSS 2015 codebook and UCI metadata (DATASET_REGISTRY.md): binary features 0 = no, "
    "1 = yes; Sex 0 = female, 1 = male; GenHlth 1 = excellent ... 5 = poor (higher = worse self-rated health); "
    "MentHlth/PhysHlth = days not good in the past 30 (0-30); Education 1-6 and Income 1-8 (higher = more); "
    "Age = _AGEG5YR codes 1-13 (18-24 ... 80+).":
        "Επαληθευμένο με το βιβλίο κωδικών BRFSS 2015 και τα μεταδεδομένα UCI (DATASET_REGISTRY.md): δυαδικές "
        "μεταβλητές 0 = όχι, 1 = ναι· Sex 0 = γυναίκα, 1 = άνδρας· GenHlth 1 = άριστη ... 5 = κακή (υψηλότερο = "
        "χειρότερη αυτοαξιολόγηση υγείας)· MentHlth/PhysHlth = ημέρες χωρίς καλή υγεία στις τελευταίες 30 (0-30)· "
        "Education 1-6 και Income 1-8 (υψηλότερο = περισσότερο)· Age = κωδικοί _AGEG5YR 1-13 (18-24 ... 80+).",
}


def bilingual(text: str | None) -> dict | None:
    """{"en": …, "el": …}; raises if the Greek version is missing."""
    if text is None:
        return None
    if text not in EL:
        raise ExportError(f"No Greek version for app text: {text!r}. Add it to export_app.EL.")
    return {"en": text, "el": EL[text]}


class ExportError(RuntimeError):
    pass


def pipeline_params(model, features: list[str], zero_as_missing: tuple[str, ...]) -> dict:
    """Flatten ZeroToMissing → median imputer → scaler → logistic regression into numbers."""
    pre, clf = model.named_steps["preprocess"], model.named_steps["model"]
    if list(clf.classes_) != [0, 1]:
        raise ExportError(f"Expected classes [0, 1], found {list(clf.classes_)}")
    steps = dict(pre.named_steps)
    if set(steps) - {"zero_to_missing", "impute", "scale"}:
        raise ExportError(f"Unexpected preprocessing steps {list(steps)}")
    imp, sc = steps["impute"], steps["scale"]
    return {"intercept": float(clf.intercept_[0]),
            "features": [{"name": f, "zero_is_missing": f in zero_as_missing, "median": float(imp.statistics_[i]),
                          "mean": float(sc.mean_[i]), "scale": float(sc.scale_[i]), "coef": float(clf.coef_[0][i])}
                         for i, f in enumerate(features)]}


def linear_scores(params: dict, X: np.ndarray) -> np.ndarray:
    """The exact formula the API and the browser evaluate (log-odds)."""
    z = np.full(len(X), params["intercept"], dtype=float)
    for j, f in enumerate(params["features"]):
        x = X[:, j].astype(float).copy()
        if f["zero_is_missing"]:
            x[x == 0] = f["median"]
        z += f["coef"] * (x - f["mean"]) / f["scale"]
    return z


def export_params(data_root: Path = DEFAULT_DATA_ROOT, results_dir: Path = DEFAULT_RESULTS,
                  seed: int = SPLIT_SEED, spec=None) -> dict:
    spec = spec or SPECS["pima"]
    d5_path = record_path(Path(results_dir), spec.id, seed)
    if not d5_path.is_file():
        raise FinalEvalError(f"{spec.id}: D5 record {d5_path} not found.")
    d5 = json.loads(d5_path.read_text())
    selected = d5["cv_selected"]["model"] if d5.get("cv_selected") else BASELINE
    if selected != "logreg":
        raise ExportError(f"{spec.id}: the D5-selected model is {selected!r}, not logreg; this export is linear only.")
    best = next(r["best_params"] for r in d5["results"] if r["model"] == "logreg")

    X, y, file_sha = load_dataset(spec, data_root)
    groups = make_groups(X, spec.group_duplicates)
    dev_idx, test_idx = dev_test_split(y, groups, seed)
    verify_split(Path(results_dir), spec, seed, test_idx, file_sha)
    X_dev, y_dev = X.iloc[dev_idx].reset_index(drop=True), y.iloc[dev_idx].reset_index(drop=True)
    del X, y, groups  # test rows are never used

    model = rebuild(spec, "logreg", best, seed, large=False).fit(X_dev, y_dev)
    params = pipeline_params(model, list(X_dev.columns), spec.zero_as_missing)
    gap = float(np.max(np.abs(linear_scores(params, X_dev.to_numpy()) - model.decision_function(X_dev))))
    if gap > PARITY_TOLERANCE:
        raise ExportError(f"Exported formula differs from scikit-learn by {gap:.2e} on development rows.")
    return {"model_name": "Pima Logistic Regression (D5)", "model_version": f"d5-{d5['run_id'].split('-')[-1]}",
            **params,
            "provenance": {"d5_record": d5["run_id"], "hyperparameters": best, "fitted_on": "development rows only",
                           "development_rows": int(len(y_dev)), "dataset_sha256": file_sha, "seed": seed,
                           "code": git_state(), "max_parity_gap_dev": gap,
                           "note": "Fitted parameters = model weights. Git-ignored; never commit."}}


def _m(m: dict | None) -> dict | None:
    if not m or m.get("point") is None:
        return None
    return {k: (None if m.get(k) is None else round(float(m[k]), 4)) for k in ("point", "lo", "hi")}


def summary(results_dir: Path = DEFAULT_RESULTS, seed: int = SPLIT_SEED, datasets=DATASET_ORDER) -> dict:
    out = []
    for ds in datasets:
        rec = load_records(Path(results_dir), ds, seed)
        final, shap = rec["final"], rec["shap"]
        selected = final["cv_selected"]["model"] if final.get("cv_selected") else BASELINE
        paired = {(p["a"], p["metric"]): p for p in final["paired_vs_baseline"]}
        models = []
        for r in final["results"]:
            if r["model"] == "dummy":
                continue
            m = r["policies"]["default"]["metrics"]
            models.append({"model": r["model"], "selected": r["model"] == selected,
                           "pr_auc": _m(m["pr_auc"]), "roc_auc": _m(m["roc_auc"]),
                           "pr_auc_vs_logreg": _m(paired.get((r["model"], "pr_auc")))})
        sel = next(r for r in final["results"] if r["model"] == selected)
        thresholds = [{"policy": p, "recall": _m(v["metrics"]["recall"]), "specificity": _m(v["metrics"]["specificity"]),
                       "precision": _m(v["metrics"]["precision"])} for p, v in sel["policies"].items()]
        sm = next(m for m in shap["models"] if m["model"] == selected)
        out.append({
            "id": ds, "title": bilingual(TITLES[ds]), "role": bilingual(ROLES[ds]), "caveat": bilingual(CAVEATS.get(ds)),
            "test_rows": final["dataset"]["test_rows"], "test_prevalence": round(final["dataset"]["test_prevalence"], 4),
            "dummy_pr_auc": round(final["dataset"]["test_prevalence"], 4),
            "selected": selected, "models": models, "thresholds": thresholds,
            "top_features": [{"feature": f["feature"], "mean_abs_shap": round(f["mean_abs_shap"], 4),
                              "direction": None if f["direction_rank_corr"] is None
                              else round(f["direction_rank_corr"], 2)} for f in sm["features"][:5]],
            "coding_note": bilingual((shap.get("coding") or {}).get("note")),
            "model_card": f"machine-learning/diabetes/results/{ds}/model_card_seed{seed}.md",
            "records": {"d5": final["run_id"], "d5_code": final["git"]["commit"][:10],
                        "explanations_code": shap["git"]["commit"][:10]},
        })
    return {"status": bilingual(SUMMARY_STATUS), "datasets": out}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WP4 exports for the app")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("params", help="D5 Pima logreg parameters (git-ignored outputs only)")
    p.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    p.add_argument("--out", type=Path, action="append", required=True)
    s = sub.add_parser("summary", help="aggregate results JSON for the app (committed)")
    s.add_argument("--out", type=Path, default=DEFAULT_SUMMARY)
    args = parser.parse_args(argv)
    try:
        if args.cmd == "params":
            params = export_params(args.data_root)
            for path in args.out:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(params, indent=2) + "\n")
                print(f"wrote {path}")
        else:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(summary(), indent=1) + "\n")
            print(f"wrote {args.out}")
    except (ExportError, FinalEvalError, FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
