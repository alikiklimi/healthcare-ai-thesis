"""WP11 part B: dissertation figures from the committed result records (no data needed).

Same rules as ``tables.py``: every value is read from a committed record. Uses
matplotlib (Agg backend). Output is deterministic (no timestamps, fixed SVG ids).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from thesis_report.tables import (  # noqa: E402
    COVID_REPORT, DATASET_LABEL, DATASETS, DERM_CLASSES, DERM_SUMMARY, MODEL_LABEL,
    d5_path, descriptive_path, load, result_for, selected_model, shap_path,
)

# Okabe–Ito palette (colour-blind safe). The CV-selected model is drawn in VERMILLION.
BLUE, ORANGE, GREEN, VERMILLION, PURPLE, SKY, YELLOW, GREY = (
    "#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7", "#56B4E9", "#F0E442", "#7F7F7F")
SERIES = (BLUE, ORANGE, GREEN, PURPLE, SKY, VERMILLION)

PANEL_TITLE = {
    "cdc_binary": "CDC BRFSS 2015 (primary)",
    "early_stage": "Early Stage (secondary)",
    "pima": "Pima (not confirmatory)",
}

RC = {
    "font.family": "DejaVu Sans",  # bundled with matplotlib; includes Greek glyphs
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": "#e5e5e5",
    "grid.linewidth": 0.6,
    "savefig.bbox": "tight",
    "svg.hashsalt": "thesis-report",  # stable element ids
    "svg.fonttype": "path",
}


@dataclass
class Figure:
    id: str
    slug: str
    title: str
    caption: str
    draw: Callable[[], plt.Figure]
    sources: list[Path] = field(default_factory=list)

    @property
    def stem(self) -> str:
        return f"{self.id}_{self.slug}"

    def save(self, out_dir: Path) -> list[Path]:
        with plt.rc_context(RC):
            fig = self.draw()
            paths = [out_dir / f"{self.stem}.png", out_dir / f"{self.stem}.svg"]
            fig.savefig(paths[0], dpi=200, metadata={"Software": None})
            fig.savefig(paths[1], metadata={"Date": None, "Creator": None})
            plt.close(fig)
        return paths


def _interval_panel(ax, labels, points, los, his, highlight, ref=None, ref_label=None):
    """Horizontal point-and-interval plot, first label on top."""
    ys = list(range(len(labels)))[::-1]
    for y, p, lo, hi, hl in zip(ys, points, los, his, highlight):
        colour = VERMILLION if hl else BLUE
        ax.errorbar(p, y, xerr=[[p - lo], [hi - p]], fmt="o", color=colour, ms=4.5, capsize=2.5, lw=1.2)
    ax.set_yticks(ys, labels)
    ax.grid(axis="y", visible=False)
    if ref is not None:
        ax.axvline(ref, color=GREY, ls="--", lw=1)
        if ref_label:  # x in data units, y just inside the bottom of the axes (clear of the title)
            ax.text(ref, 0.02, f" {ref_label}", transform=ax.get_xaxis_transform(),
                    fontsize=7.5, color=GREY, ha="left", va="bottom")


# ── diabetes ─────────────────────────────────────────────────────────────────

def f1_pr_auc() -> plt.Figure:
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.2))
    for ax, ds in zip(axes, DATASETS):
        r = load(d5_path(ds))
        sel = selected_model(r)
        learned = [x for x in r["results"] if x["model"] != "dummy"]
        m = [x["policies"]["default"]["metrics"]["pr_auc"] for x in learned]
        floor = result_for(r, "dummy")["policies"]["default"]["metrics"]["pr_auc"]["point"]
        _interval_panel(ax, [MODEL_LABEL[x["model"]] for x in learned],
                        [v["point"] for v in m], [v["lo"] for v in m], [v["hi"] for v in m],
                        [x["model"] == sel for x in learned], ref=floor, ref_label="no skill")
        ax.set_title(PANEL_TITLE[ds])
        ax.set_xlabel("Test PR-AUC (95% CI)")
        if ds != DATASETS[0]:
            ax.set_yticklabels([])
    fig.tight_layout()
    return fig


def f2_paired() -> plt.Figure:
    fig, axes = plt.subplots(1, 3, figsize=(10, 2.8))
    for ax, ds in zip(axes, DATASETS):
        r = load(d5_path(ds))
        sel = selected_model(r)
        diffs = [d for d in r["paired_vs_baseline"] if d["metric"] == "pr_auc"]
        _interval_panel(ax, [MODEL_LABEL[d["a"]] for d in diffs], [d["point"] for d in diffs],
                        [d["lo"] for d in diffs], [d["hi"] for d in diffs],
                        [d["a"] == sel for d in diffs], ref=0)
        ax.set_title(PANEL_TITLE[ds])
        ax.set_xlabel("PR-AUC minus logistic regression")
        if ds != DATASETS[0]:
            ax.set_yticklabels([])
    fig.tight_layout()
    return fig


def f3_shap(top: int = 10) -> plt.Figure:
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.6))
    for ax, ds in zip(axes, DATASETS):
        s = load(shap_path(ds))
        m = next(x for x in s["models"] if x["role"] == "CV-selected")
        feats = m["features"][:top][::-1]
        ys = range(len(feats))
        vals = [f["mean_abs_shap"] for f in feats]
        ax.barh(ys, vals, color=BLUE, height=0.65,
                xerr=[[v - f["mean_abs_lo"] for v, f in zip(vals, feats)],
                      [f["mean_abs_hi"] - v for v, f in zip(vals, feats)]],
                error_kw={"lw": 0.9, "capsize": 2, "ecolor": "#333333"})
        ax.set_yticks(list(ys), [f["feature"] for f in feats])
        ax.grid(axis="y", visible=False)
        ax.set_title(f"{PANEL_TITLE[ds]}\n{MODEL_LABEL[m['model']]}")
        ax.set_xlabel("Mean |SHAP| (log-odds scale)")
    fig.tight_layout()
    return fig


def f4_calibration() -> plt.Figure:
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.4), sharey=True)
    for ax, ds in zip(axes, DATASETS):
        r = load(d5_path(ds))
        sel = selected_model(r)
        models = ["logreg"] + ([sel] if sel != "logreg" else [])
        ax.plot([0, 1], [0, 1], color=GREY, ls="--", lw=1, label="perfect calibration")
        for model, colour in zip(models, (BLUE, VERMILLION)):
            cal = result_for(r, model).get("calibration")
            if not cal:
                ax.text(0.97, 0.05, f"{MODEL_LABEL[model]}: decision values,\nnot probabilities (not shown)",
                        ha="right", va="bottom", fontsize=7.5, color=GREY, transform=ax.transAxes)
                continue
            bins = [b for b in cal["bins"] if b["n"] > 0]
            xs, ys = [b["mean_pred"] for b in bins], [b["observed_rate"] for b in bins]
            total = sum(b["n"] for b in bins)
            ax.plot(xs, ys, "-", color=colour, lw=1.1, label=f"{MODEL_LABEL[model]} (ECE {cal['ece']:.3f})")
            # Marker area ∝ share of test rows in the bin, so sparse bins look as light as they are.
            ax.scatter(xs, ys, s=[6 + 250 * b["n"] / total for b in bins], color=colour, zorder=3,
                       edgecolors="white", linewidths=0.5)
        ax.set_xlim(-0.03, 1.03)
        ax.set_ylim(-0.03, 1.03)
        ax.set_aspect("equal")
        ax.set_title(PANEL_TITLE[ds])
        ax.set_xlabel("Mean predicted score (bin)")
        ax.legend(fontsize=7, loc="upper left", frameon=False)
    axes[0].set_ylabel("Observed positive share")
    fig.tight_layout()
    return fig


def _with_bmi() -> list[str]:
    """Datasets whose descriptive record has BMI bands (Early Stage has no BMI variable)."""
    return [ds for ds in DATASETS if load(descriptive_path(ds))["tables"].get("by_bmi")]


def f7_bmi_bands() -> plt.Figure:
    datasets = _with_bmi()
    fig, axes = plt.subplots(1, len(datasets), figsize=(3.4 * len(datasets), 3), sharey=True, squeeze=False)
    axes = axes[0]
    for ax, ds in zip(axes, datasets):
        bands = load(descriptive_path(ds))["tables"]["by_bmi"]
        xs = range(len(bands))
        for x, b in zip(xs, bands):
            if b["proportion"] is None:
                ax.text(x, 3, "n < 10\nsuppressed", ha="center", va="bottom", fontsize=7, color=GREY)
                continue
            p = 100 * b["proportion"]
            ax.errorbar(x, p, yerr=[[p - 100 * b["lo"]], [100 * b["hi"] - p]], fmt="o", color=BLUE,
                        ms=4.5, capsize=3, lw=1.2)
        ax.set_xticks(list(xs), [b["band"].replace(">=", "≥") for b in bands])
        ax.set_xlim(-0.5, len(bands) - 0.5)
        ax.set_title(PANEL_TITLE[ds])
        ax.set_xlabel("BMI band (kg/m²)")
    axes[0].set_ylabel("Positive label share, % (95% Wilson CI)")
    axes[0].set_ylim(bottom=0)
    fig.tight_layout()
    return fig


# ── dermatology ──────────────────────────────────────────────────────────────

def f5_derm_folds() -> plt.Figure:
    summary = load(DERM_SUMMARY)
    fig, ax = plt.subplots(figsize=(6, 2.6))
    for y, s in zip(range(len(summary))[::-1], summary):
        ba = s["metrics"]["balanced_accuracy"]
        ax.scatter(ba["folds"], [y] * len(ba["folds"]), color=BLUE, s=18, zorder=3, label="fold" if y == len(summary) - 1 else None)
        ax.plot([ba["mean"]] * 2, [y - 0.3, y + 0.3], color=VERMILLION, lw=2, label="mean" if y == len(summary) - 1 else None)
    ax.set_yticks(list(range(len(summary)))[::-1], [MODEL_LABEL[s["setting"]["model"]] for s in summary])
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Validation balanced accuracy (5 folds)")
    ax.legend(fontsize=7.5, frameon=False, loc="lower right")
    fig.tight_layout()
    return fig


def f6_derm_classes() -> plt.Figure:
    summary = load(DERM_SUMMARY)
    fig, ax = plt.subplots(figsize=(8, 3))
    width = 0.8 / len(summary)
    for i, (s, colour) in enumerate(zip(summary, (VERMILLION, BLUE, SKY))):
        rec = s["per_class_recall"]
        xs = [c + (i - (len(summary) - 1) / 2) * width for c in range(len(DERM_CLASSES))]
        ax.bar(xs, [rec[c]["mean"] for c in DERM_CLASSES], width, color=colour,
               yerr=[rec[c]["sd"] for c in DERM_CLASSES], error_kw={"lw": 0.8, "capsize": 1.5},
               label=MODEL_LABEL[s["setting"]["model"]])
    ax.set_xticks(range(len(DERM_CLASSES)), DERM_CLASSES)
    ax.grid(axis="x", visible=False)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Recall (mean ± SD over folds)")
    ax.legend(fontsize=7.5, frameon=False, ncols=3, loc="upper left")
    fig.tight_layout()
    return fig


# ── COVID-19 ─────────────────────────────────────────────────────────────────

def f8_covid() -> plt.Figure:
    r = load(COVID_REPORT)
    countries = list(r["analyses"]["primary"].items())
    fig, axes = plt.subplots(1, len(countries), figsize=(10.5, 2.9), sharey=True)
    models = list(dict.fromkeys(f["model"] for _, a in countries for f in a["forecast"]))
    # In this record SES has exactly the naive errors everywhere: draw naive thick and black
    # underneath so both stay visible, and say so in the legend.
    same_as_naive = all(
        f_ses["mase"] == f_nv["mase"]
        for _, a in countries for f_ses in a["forecast"] if f_ses["model"] == "ses"
        for f_nv in a["forecast"] if f_nv["model"] == "naive" and f_nv["h"] == f_ses["h"])
    style = {"naive": {"color": "black", "lw": 3, "zorder": 1}}
    colours = iter((ORANGE, GREEN, PURPLE, SKY, BLUE))
    for model in models:
        if model not in style:
            style[model] = {"color": next(colours), "lw": 1.1, "zorder": 2}
    for ax, (_, a) in zip(axes, countries):
        for model in models:
            pts = sorted((f["h"], f["mase"]) for f in a["forecast"]
                         if f["model"] == model and f["mase"] is not None)
            label = MODEL_LABEL.get(model, model) + (" (= naive)" if model == "ses" and same_as_naive else "")
            ax.plot([h for h, _ in pts], [m for _, m in pts], "-o", ms=3, label=label, **style[model])
        ax.axhline(1, color=GREY, ls="--", lw=0.8)
        ax.set_yscale("log")
        ax.set_title(a["descriptive"]["country"])
        ax.set_xlabel("Horizon (weeks)")
        ax.set_xticks(sorted({f["h"] for f in a["forecast"]}))
    axes[0].set_ylabel("MASE (log scale)")
    axes[-1].legend(fontsize=7, frameon=False, loc="center left", bbox_to_anchor=(1.02, 0.5))
    fig.tight_layout()
    return fig


def all_figures() -> list[Figure]:
    d5 = [d5_path(ds) for ds in DATASETS]
    return [
        Figure("F1", "d5_pr_auc", "Diabetes: test PR-AUC by model (D5)",
               "Points: PR-AUC on the held-out test rows; bars: 95% bootstrap interval. Orange-red: model "
               "chosen by development CV before the test. Dashed line: no-skill level (test prevalence). "
               "Axes differ between panels; the datasets are separate tasks and must not be compared.",
               f1_pr_auc, d5),
        Figure("F2", "d5_paired_vs_logreg", "Diabetes: PR-AUC difference against logistic regression (test)",
               "Paired bootstrap differences (95% interval). An interval crossing 0 means the test set does "
               "not distinguish the model from logistic regression.", f2_paired, d5),
        Figure("F3", "shap_top_features", "Diabetes: top features of the CV-selected models",
               "Mean absolute interventional Shapley value on development rows (95% bootstrap interval), "
               "on the model's log-odds scale. Describes what the model uses, not causes of disease.",
               f3_shap, [shap_path(ds) for ds in DATASETS]),
        Figure("F4", "d5_calibration", "Diabetes: calibration on the test rows",
               "Reliability diagram (10 equal-width bins; empty bins omitted; marker area ∝ test rows in "
               "the bin) for logistic regression and the CV-selected model. Small test sets (Early Stage "
               "104 rows, Pima 154) give noisy bins. "
               "Scores are model outputs, not clinical risk.", f4_calibration, d5),
        Figure("F5", "derm_cv_folds", "Dermatology: validation balanced accuracy per fold (HAM10000)",
               "Each point is one validation fold of the lesion-grouped 5-fold CV; the bar is the mean. "
               "Development evidence only; the ISIC 2018 hold-out was not used.",
               f5_derm_folds, [DERM_SUMMARY]),
        Figure("F6", "derm_class_recall", "Dermatology: per-class recall (5-fold CV)",
               "Mean recall per diagnostic class with the SD over folds. Not a diagnostic accuracy claim.",
               f6_derm_classes, [DERM_SUMMARY]),
        Figure("F7", "bmi_bands", "Diabetes label share by BMI band (development rows)",
               "Unweighted sample proportions with 95% Wilson intervals; cells under 10 rows suppressed. "
               "Not population prevalence. Early Stage is not shown: it has no BMI variable.",
               f7_bmi_bands, [descriptive_path(ds) for ds in _with_bmi()]),
        Figure("F8", "covid_mase", "COVID-19: forecast error by horizon (WHO weekly reported cases)",
               "Mean absolute scaled error (MASE) of log(1 + weekly reported cases) by horizon, rolling "
               "origin. MASE divides each error by the mean absolute one-step change in that origin's "
               "training data, so the dashed line at 1 is the typical one-week change. Simple exponential "
               "smoothing has exactly the naive errors in every country and horizon of this record, so its "
               "line lies on the naive line. Forecasts of a "
               "reporting series, not of infections. Source: " + load(COVID_REPORT)["citation"],
               f8_covid, [COVID_REPORT]),
    ]
