"""WP11 part B: dissertation tables from the committed result records (no data needed).

Every number is read from a committed record; nothing is recomputed from data and no
test row is rescored. Each table carries the records it came from, so every claim in
the dissertation can be traced to a run (roadmap, weeks 21–22).

Standard library only, so CI can keep the committed tables in sync with the records.
Figures (matplotlib) live in ``figures.py``; ``build.py`` writes both.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
ML = REPO_ROOT / "machine-learning"
DIABETES = ML / "diabetes" / "results"
DERM = ML / "dermatology" / "results" / "ham10000"
COVID = ML / "covid" / "results" / "who_weekly"
SEED = 20261130

DATASETS = ("cdc_binary", "early_stage", "pima")
DATASET_LABEL = {
    "cdc_binary": "CDC BRFSS 2015",
    "early_stage": "Early Stage",
    "pima": "Pima",
}
DATASET_ROLE = {
    "cdc_binary": "primary evidence",
    "early_stage": "secondary evidence",
    "pima": "not confirmatory (test rows seen in Experiment 0)",
}
MODEL_LABEL = {
    "dummy": "Dummy (class prior)",
    "logreg": "Logistic regression",
    "tree": "Decision tree",
    "random_forest": "Random forest",
    "hist_gb": "Hist. gradient boosting",
    "svm": "SVM (RBF)",
    "mlp": "MLP",
    "resnet18": "ResNet-18 (fine-tuned)",
    "small_cnn": "Small CNN (from scratch)",
    "resnet18_frozen": "ResNet-18 (frozen features)",
    "naive": "Naive",
    "drift": "Drift",
    "snaive": "Seasonal naive",
    "ses": "Simple exp. smoothing",
    "holt_damped": "Holt (damped trend)",
    "lag_ridge": "Lagged ridge regression",
}
METRIC_LABEL = {"pr_auc": "PR-AUC", "roc_auc": "ROC-AUC"}
POLICY_LABEL = {"default": "Default rule", "max_f1": "Max F1", "recall_0.80": "Recall ≥ 0.80"}
DERM_CLASSES = ("akiec", "bcc", "bkl", "df", "mel", "nv", "vasc")

NOT_DIAGNOSTIC = "Research prototype; model scores, not clinical risk. Not for diagnosis."


# ── records ──────────────────────────────────────────────────────────────────

def load(path: Path) -> dict:
    return json.loads(path.read_text())


def d5_path(ds: str) -> Path:
    return DIABETES / ds / f"final_test_seed{SEED}.json"


def shap_path(ds: str) -> Path:
    return DIABETES / ds / f"shap_dev_seed{SEED}.json"


def descriptive_path(ds: str) -> Path:
    return DIABETES / ds / f"descriptive_dev_seed{SEED}.json"


DERM_SUMMARY = DERM / "cv_summary.json"
DERM_SPLIT = DERM / "split_seed20261201.json"
COVID_REPORT = COVID / "who_weekly_report.json"


def rel(p: Path) -> str:
    return p.relative_to(REPO_ROOT).as_posix()


def source(p: Path) -> dict:
    """Provenance entry for a record: path, SHA-256 of the committed file, and its run id."""
    rec = load(p) if p.suffix == ".json" else {}
    if not isinstance(rec, dict):  # e.g. the dermatology CV summary is a list of settings
        rec = {}
    entry = {"path": rel(p), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
    for key in ("run_id", "d5_record"):
        if isinstance(rec.get(key), str):
            entry[key] = rec[key]
    commit = (rec.get("git") or {}).get("commit")
    if commit:
        entry["commit"] = commit[:7]
    return entry


def selected_model(d5: dict) -> str:
    return d5["cv_selected"]["model"]


def result_for(d5: dict, model: str) -> dict:
    return next(r for r in d5["results"] if r["model"] == model)


# ── formatting ───────────────────────────────────────────────────────────────

def f3(x: float | None) -> str:
    return "—" if x is None else f"{x:.3f}"


def signed(x: float) -> str:
    return f"{x:+.3f}"


def ci(m: dict | None, fmt=f3) -> str:
    """Point estimate with its 95% bootstrap interval, e.g. 0.433 [0.421, 0.445]."""
    if not m or m.get("point") is None:
        return "—"
    if m.get("lo") is None or m.get("hi") is None:
        return fmt(m["point"])
    return f"{fmt(m['point'])} [{fmt(m['lo'])}, {fmt(m['hi'])}]"


def mean_sd(m: dict) -> str:
    return f"{m['mean']:.3f} ± {m['sd']:.3f}"


def pct_ci(p: float | None, lo: float | None, hi: float | None) -> str:
    if p is None:
        return "suppressed (n < 10)"
    return f"{100 * p:.1f}% [{100 * lo:.1f}, {100 * hi:.1f}]"


# ── table model ──────────────────────────────────────────────────────────────

@dataclass
class Table:
    id: str
    slug: str
    title: str
    caption: str
    columns: list[str]
    rows: list[list[str]]
    sources: list[Path] = field(default_factory=list)

    @property
    def stem(self) -> str:
        return f"{self.id}_{self.slug}"

    def markdown(self) -> str:
        out = [f"# {self.id}. {self.title}", "", self.caption, ""]
        out.append("| " + " | ".join(self.columns) + " |")
        out.append("|" + "|".join("---" for _ in self.columns) + "|")
        out += ["| " + " | ".join(cell.replace("|", "\\|") for cell in row) + " |" for row in self.rows]
        out += ["", "Sources: " + ", ".join(f"`{rel(s)}`" for s in self.sources), ""]
        return "\n".join(out)

    def csv(self) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf, lineterminator="\n")
        writer.writerow(self.columns)
        writer.writerows(self.rows)
        return buf.getvalue()


# ── tables ───────────────────────────────────────────────────────────────────

def t1_datasets() -> Table:
    rows, sources = [], []
    for ds in DATASETS:
        p = d5_path(ds)
        r = load(p)
        sources.append(p)
        rows.append([
            DATASET_LABEL[ds], "binary diabetes label", DATASET_ROLE[ds],
            f"{r['split']['n_dev']:,}", f"{r['split']['n_test']:,}",
            f"{100 * r['dataset']['test_prevalence']:.1f}%",
            "yes (duplicate groups kept together)" if r["split"]["group_duplicates"] else "no",
        ])
    split = load(DERM_SPLIT)
    sources.append(DERM_SPLIT)
    rows.append([
        "HAM10000", "7 dermoscopic classes", "development CV (ISIC 2018 hold-out not used yet)",
        f"{split['n_images']:,} images", "—", "—",
        f"yes (by lesion; {split['n_groups']:,} lesions, {split['n_folds']} folds)",
    ])
    return Table(
        "T1", "datasets", "Datasets and frozen splits",
        "Development/test sizes and test prevalence from the frozen splits recorded with each result. "
        "Datasets are analysed separately and never combined or compared as equivalent tasks.",
        ["Dataset", "Task", "Role", "Development", "Test", "Test prevalence", "Grouped split"],
        rows, sources,
    )


def t2_d5_results() -> Table:
    rows, sources = [], []
    for ds in DATASETS:
        p = d5_path(ds)
        r = load(p)
        sources.append(p)
        sel = selected_model(r)
        cv = r["cv_selected"]["cv_pr_auc_by_model"]
        for res in r["results"]:
            m = res["policies"]["default"]["metrics"]
            cal = res.get("calibration") or {}
            rows.append([
                DATASET_LABEL[ds],
                MODEL_LABEL[res["model"]] + (" ★" if res["model"] == sel else ""),
                f3(cv.get(res["model"])),
                ci(m["pr_auc"]), ci(m["roc_auc"]), ci(m.get("brier")),
                f3(cal.get("ece")),
            ])
    return Table(
        "T2", "d5_test_results", "Diabetes: one-time test results (D5)",
        "Each model refit on development rows and scored once on the held-out test rows. "
        "95% percentile bootstrap intervals (2000 resamples; cluster resampling over duplicate groups "
        "for Early Stage). ★ = model selected by development CV (PR-AUC), chosen before the test. "
        "CV PR-AUC is the development estimate used for that choice. Brier and ECE are for probability "
        "scores only. Pima is not confirmatory (its test rows were seen in Experiment 0). " + NOT_DIAGNOSTIC,
        ["Dataset", "Model", "CV PR-AUC", "Test PR-AUC [95% CI]", "Test ROC-AUC [95% CI]",
         "Brier [95% CI]", "ECE"],
        rows, sources,
    )


def t3_paired() -> Table:
    rows, sources = [], []
    for ds in DATASETS:
        p = d5_path(ds)
        r = load(p)
        sources.append(p)
        for d in r["paired_vs_baseline"]:
            excludes_zero = d["lo"] is not None and (d["lo"] > 0 or d["hi"] < 0)
            rows.append([
                DATASET_LABEL[ds], MODEL_LABEL[d["a"]], METRIC_LABEL[d["metric"]],
                f"{signed(d['point'])} [{signed(d['lo'])}, {signed(d['hi'])}]",
                "yes" if excludes_zero else "no",
            ])
    return Table(
        "T3", "paired_vs_logreg", "Diabetes: paired differences against logistic regression (test)",
        "Model minus logistic regression on the same bootstrap resamples (95% interval). "
        "An interval containing 0 means the test set does not distinguish the two models; it does not "
        "mean they are equivalent.",
        ["Dataset", "Model", "Metric", "Difference vs logreg [95% CI]", "Interval excludes 0"],
        rows, sources,
    )


def t4_policies() -> Table:
    rows, sources = [], []
    for ds in DATASETS:
        p = d5_path(ds)
        r = load(p)
        sources.append(p)
        sel = selected_model(r)
        res = result_for(r, sel)
        for pol in ("default", "max_f1", "recall_0.80"):
            pr = res["policies"][pol]
            m = pr["metrics"]
            rows.append([
                DATASET_LABEL[ds], MODEL_LABEL[sel], POLICY_LABEL[pol],
                "predict" if pol == "default" else f"{pr['threshold']:.4g}",
                ci(m["recall"]), ci(m["specificity"]), ci(m["precision"]), ci(m["f1"]),
            ])
    return Table(
        "T4", "threshold_policies", "Diabetes: decision rules for the CV-selected model (test)",
        "Thresholds were chosen on out-of-fold development scores, then applied once to the test rows. "
        "The recall ≥ 0.80 rule targets 0.80 on development data; test recall can differ, especially on "
        "small test sets. " + NOT_DIAGNOSTIC,
        ["Dataset", "Model", "Rule", "Threshold", "Recall [95% CI]", "Specificity [95% CI]",
         "Precision [95% CI]", "F1 [95% CI]"],
        rows, sources,
    )


def t5_shap(top: int = 10) -> Table:
    rows, sources = [], []
    for ds in DATASETS:
        p = shap_path(ds)
        s = load(p)
        sources.append(p)
        m = next(x for x in s["models"] if x["role"] == "CV-selected")
        st = m["stability"]
        for f in m["features"][:top]:
            rows.append([
                DATASET_LABEL[ds], MODEL_LABEL[m["model"]], str(f["rank"]), f["feature"],
                f"{f['mean_abs_shap']:.3f} [{f['mean_abs_lo']:.3f}, {f['mean_abs_hi']:.3f}]",
                f"{f['mean_shap']:+.3f}",
                f"{st['importance_rank_corr']:.2f}",
            ])
    return Table(
        "T5", "shap_top_features", f"Diabetes: top {top} features by mean |Shapley value| (development rows)",
        "Interventional Shapley values for the CV-selected model, on development rows only, on the "
        "model's margin (log-odds) scale. 95% bootstrap interval over explained rows. Rank stability = "
        "Spearman correlation of importances with a second sampling seed. These describe what the model "
        "uses, not causes of disease.",
        ["Dataset", "Model", "Rank", "Feature", "Mean |SHAP| [95% CI]", "Mean SHAP", "Rank stability"],
        rows, sources,
    )


def t6_derm_cv() -> Table:
    summary = load(DERM_SUMMARY)
    rows = []
    for s in summary:
        st, m = s["setting"], s["metrics"]
        rows.append([
            MODEL_LABEL[st["model"]], f"{st['lr']:g}", f"{st['epochs']} / {st['patience']}",
            mean_sd(m["balanced_accuracy"]), mean_sd(m["macro_f1"]), mean_sd(m["macro_auroc_ovr"]),
            mean_sd(m["accuracy"]), ", ".join(str(e) for e in s["best_epochs"]),
        ])
    return Table(
        "T6", "derm_cv", "Dermatology: HAM10000 5-fold development cross-validation",
        "Mean ± sample SD over the 5 validation folds of the frozen lesion-grouped split. Development "
        "evidence for model choice, not a final test result; the ISIC 2018 hold-out was not used. Means are "
        "slightly optimistic: fold 0 also chose the learning rates, and each validation fold chose its best "
        "epoch. Balanced accuracy was the predeclared selection metric. " + NOT_DIAGNOSTIC,
        ["Model", "LR", "Max epochs / patience", "Balanced acc.", "Macro-F1", "Macro AUROC (OvR)",
         "Accuracy", "Best epoch per fold"],
        rows, [DERM_SUMMARY],
    )


def t7_derm_classes() -> Table:
    summary = load(DERM_SUMMARY)
    rows = [
        [MODEL_LABEL[s["setting"]["model"]], *(mean_sd(s["per_class_recall"][c]) for c in DERM_CLASSES)]
        for s in summary
    ]
    return Table(
        "T7", "derm_class_recall", "Dermatology: per-class recall (5-fold development CV)",
        "Mean ± sample SD over folds. Small classes (e.g. df, vasc, akiec) have few images per fold, so "
        "their recall varies more between folds.",
        ["Model", *DERM_CLASSES], rows, [DERM_SUMMARY],
    )


def t8_descriptive() -> Table:
    rows, sources = [], []
    for ds in DATASETS:
        p = descriptive_path(ds)
        d = load(p)
        sources.append(p)
        t = d["tables"]
        o = t["overall"]
        rows.append([DATASET_LABEL[ds], "All", "all", f"{o['n']:,}", pct_ci(o["proportion"], o["lo"], o["hi"])])
        for kind, key in (("Age", "by_age"), ("BMI", "by_bmi")):
            for b in t.get(key) or []:
                n = b["n"] if isinstance(b["n"], str) else f"{b['n']:,}"
                rows.append([DATASET_LABEL[ds], kind, b["band"], n, pct_ci(b["proportion"], b["lo"], b["hi"])])
    return Table(
        "T8", "age_bmi_prevalence", "Diabetes label share by age and BMI band (development rows)",
        "Unweighted sample proportions with 95% Wilson intervals, development rows only. Cells with fewer "
        "than 10 rows are suppressed. Sample proportions, not population prevalence: none of these "
        "samples is representative of a population.",
        ["Dataset", "Grouping", "Band", "n", "Positive label share [95% CI]"],
        rows, sources,
    )


def t9_covid() -> Table:
    r = load(COVID_REPORT)
    rows = []
    for code, a in r["analyses"]["primary"].items():
        for f in a["forecast"]:
            diff = ("—" if f["diff_mae_log_vs_naive"] is None else
                    f"{signed(f['diff_mae_log_vs_naive'])} [{signed(f['diff_lo'])}, {signed(f['diff_hi'])}]")
            rows.append([
                a["descriptive"]["country"], str(f["h"]), MODEL_LABEL.get(f["model"], f["model"]),
                str(f["n_origins"]), f"{f['mae_log']:.3f}",
                "n/a" if f["mase"] is None else f"{f['mase']:.2f}", diff,
            ])
    return Table(
        "T9", "covid_forecasts", "COVID-19: rolling-origin forecast accuracy of WHO weekly reported cases",
        "Target log(1 + weekly reported cases); h = forecast horizon in weeks; rolling origin, step 1 week, "
        "at least 52 training weeks. MASE = absolute error divided by the mean absolute one-step change in "
        "that origin's training data. ΔMAE = difference in MAE (log) from the naive forecast at the same "
        "origins, with a 95% moving-block bootstrap interval (negative = better than naive). Forecasts of a "
        "reporting series, not of infections. Source: " + r["citation"],
        ["Country", "h (weeks)", "Model", "Origins", "MAE (log)", "MASE", "ΔMAE vs naive [95% CI]"],
        rows, [COVID_REPORT],
    )


TABLES = (t1_datasets, t2_d5_results, t3_paired, t4_policies, t5_shap,
          t6_derm_cv, t7_derm_classes, t8_descriptive, t9_covid)


def all_tables() -> list[Table]:
    return [make() for make in TABLES]
