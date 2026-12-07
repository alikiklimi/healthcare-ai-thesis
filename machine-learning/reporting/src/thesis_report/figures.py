"""WP11 part B: dissertation figures from the committed result records (no data needed).

Same rules as ``tables.py``: every value is read from a committed record. Uses
matplotlib (Agg backend). Output is deterministic (no timestamps, fixed SVG ids).
Each figure is drawn in English and Greek; in Greek the tick labels use a decimal comma.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import partial
from pathlib import Path
from typing import Callable

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter, ScalarFormatter  # noqa: E402

from thesis_report.i18n import decimal_text, number, t as text  # noqa: E402
from thesis_report.tables import (  # noqa: E402
    COVID_REPORT, DATASETS, DERM_CLASSES, DERM_HOLDOUT, DERM_SUMMARY,
    d5_path, descriptive_path, load, result_for, selected_model, shap_path,
)

# Okabe–Ito palette (colour-blind safe). The CV-selected model is drawn in VERMILLION.
BLUE, ORANGE, GREEN, VERMILLION, PURPLE, SKY, YELLOW, GREY = (
    "#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7", "#56B4E9", "#F0E442", "#7F7F7F")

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
    "axes.unicode_minus": True,
}


@dataclass
class Figure:
    id: str
    slug: str
    title: str
    caption: str
    draw: Callable[[], plt.Figure]
    sources: list[Path] = field(default_factory=list)
    lang: str = "en"

    @property
    def stem(self) -> str:
        return f"{self.id}_{self.slug}"

    def save(self, out_dir: Path) -> list[Path]:
        with plt.rc_context(RC):
            fig = self.draw()
            if self.lang == "el":
                _decimal_comma(fig)
            paths = [out_dir / f"{self.stem}.png", out_dir / f"{self.stem}.svg"]
            fig.savefig(paths[0], dpi=200, metadata={"Software": None})
            fig.savefig(paths[1], metadata={"Date": None, "Creator": None})
            plt.close(fig)
        return paths


class _CommaFormatter(ScalarFormatter):
    def __call__(self, x, pos=None):
        return super().__call__(x, pos).replace(".", ",")


def _decimal_comma(fig: plt.Figure) -> None:
    """Greek tick labels: 0,4 instead of 0.4 on every linear numeric axis."""
    for ax in fig.axes:
        for axis, scale in ((ax.xaxis, ax.get_xscale()), (ax.yaxis, ax.get_yscale())):
            if scale == "linear" and isinstance(axis.get_major_formatter(), ScalarFormatter):
                axis.set_major_formatter(_CommaFormatter())
        if ax.get_yscale() == "log":  # plain decimals on the log axis (1, 2, 5, 10 …)
            ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: decimal_text(f"{v:g}", "el")))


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

def f1_pr_auc(lang: str) -> plt.Figure:
    tx = text(lang)
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.2))
    for ax, ds in zip(axes, DATASETS):
        r = load(d5_path(ds))
        sel = selected_model(r)
        learned = [x for x in r["results"] if x["model"] != "dummy"]
        m = [x["policies"]["default"]["metrics"]["pr_auc"] for x in learned]
        floor = result_for(r, "dummy")["policies"]["default"]["metrics"]["pr_auc"]["point"]
        _interval_panel(ax, [tx["model"][x["model"]] for x in learned],
                        [v["point"] for v in m], [v["lo"] for v in m], [v["hi"] for v in m],
                        [x["model"] == sel for x in learned], ref=floor, ref_label=tx["w"]["no_skill"])
        ax.set_title(tx["panel"][ds])
        ax.set_xlabel(tx["axis"]["f1_x"])
        if ds != DATASETS[0]:
            ax.set_yticklabels([])
    fig.tight_layout()
    return fig


def f2_paired(lang: str) -> plt.Figure:
    tx = text(lang)
    fig, axes = plt.subplots(1, 3, figsize=(10, 2.8))
    for ax, ds in zip(axes, DATASETS):
        r = load(d5_path(ds))
        sel = selected_model(r)
        diffs = [d for d in r["paired_vs_baseline"] if d["metric"] == "pr_auc"]
        _interval_panel(ax, [tx["model"][d["a"]] for d in diffs], [d["point"] for d in diffs],
                        [d["lo"] for d in diffs], [d["hi"] for d in diffs],
                        [d["a"] == sel for d in diffs], ref=0)
        ax.set_title(tx["panel"][ds])
        ax.set_xlabel(tx["axis"]["f2_x"])
        if ds != DATASETS[0]:
            ax.set_yticklabels([])
    fig.tight_layout()
    return fig


def f3_shap(lang: str, top: int = 10) -> plt.Figure:
    tx = text(lang)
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
        ax.set_title(f"{tx['panel'][ds]}\n{tx['model'][m['model']]}")
        ax.set_xlabel(tx["axis"]["f3_x"])
    fig.tight_layout()
    return fig


def f4_calibration(lang: str) -> plt.Figure:
    tx = text(lang)
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.4), sharey=True)
    for ax, ds in zip(axes, DATASETS):
        r = load(d5_path(ds))
        sel = selected_model(r)
        models = ["logreg"] + ([sel] if sel != "logreg" else [])
        ax.plot([0, 1], [0, 1], color=GREY, ls="--", lw=1, label=tx["w"]["perfect"])
        for model, colour in zip(models, (BLUE, VERMILLION)):
            cal = result_for(r, model).get("calibration")
            if not cal:
                ax.text(0.97, 0.05, tx["w"]["not_prob"].format(model=tx["model"][model]),
                        ha="right", va="bottom", fontsize=7.5, color=GREY, transform=ax.transAxes)
                continue
            bins = [b for b in cal["bins"] if b["n"] > 0]
            xs, ys = [b["mean_pred"] for b in bins], [b["observed_rate"] for b in bins]
            total = sum(b["n"] for b in bins)
            ax.plot(xs, ys, "-", color=colour, lw=1.1,
                    label=f"{tx['model'][model]} (ECE {number(cal['ece'], 3, lang)})")
            # Marker area ∝ share of test rows in the bin, so sparse bins look as light as they are.
            ax.scatter(xs, ys, s=[6 + 250 * b["n"] / total for b in bins], color=colour, zorder=3,
                       edgecolors="white", linewidths=0.5)
        ax.set_xlim(-0.03, 1.03)
        ax.set_ylim(-0.03, 1.03)
        ax.set_aspect("equal")
        ax.set_title(tx["panel"][ds])
        ax.set_xlabel(tx["axis"]["f4_x"])
        ax.legend(fontsize=7, loc="upper left", frameon=False)
    axes[0].set_ylabel(tx["axis"]["f4_y"])
    fig.tight_layout()
    return fig


def _with_bmi() -> list[str]:
    """Datasets whose descriptive record has BMI bands (Early Stage has no BMI variable)."""
    return [ds for ds in DATASETS if load(descriptive_path(ds))["tables"].get("by_bmi")]


def f7_bmi_bands(lang: str) -> plt.Figure:
    tx = text(lang)
    datasets = _with_bmi()
    fig, axes = plt.subplots(1, len(datasets), figsize=(3.4 * len(datasets), 3), sharey=True, squeeze=False)
    axes = axes[0]
    for ax, ds in zip(axes, datasets):
        bands = load(descriptive_path(ds))["tables"]["by_bmi"]
        xs = range(len(bands))
        for x, b in zip(xs, bands):
            if b["proportion"] is None:
                ax.text(x, 3, tx["w"]["suppressed_fig"], ha="center", va="bottom", fontsize=7, color=GREY)
                continue
            p = 100 * b["proportion"]
            ax.errorbar(x, p, yerr=[[p - 100 * b["lo"]], [100 * b["hi"] - p]], fmt="o", color=BLUE,
                        ms=4.5, capsize=3, lw=1.2)
        ax.set_xticks(list(xs), [decimal_text(b["band"].replace(">=", "≥"), lang) for b in bands])
        ax.set_xlim(-0.5, len(bands) - 0.5)
        ax.set_title(tx["panel"][ds])
        ax.set_xlabel(tx["axis"]["f7_x"])
    axes[0].set_ylabel(tx["axis"]["f7_y"])
    axes[0].set_ylim(bottom=0)
    fig.tight_layout()
    return fig


# ── dermatology ──────────────────────────────────────────────────────────────

def f5_derm_folds(lang: str) -> plt.Figure:
    tx = text(lang)
    summary = load(DERM_SUMMARY)
    fig, ax = plt.subplots(figsize=(6, 2.6))
    top = len(summary) - 1
    for y, s in zip(range(len(summary))[::-1], summary):
        ba = s["metrics"]["balanced_accuracy"]
        ax.scatter(ba["folds"], [y] * len(ba["folds"]), color=BLUE, s=18, zorder=3,
                   label=tx["w"]["fold"] if y == top else None)
        ax.plot([ba["mean"]] * 2, [y - 0.3, y + 0.3], color=VERMILLION, lw=2,
                label=tx["w"]["mean"] if y == top else None)
    ax.set_yticks(list(range(len(summary)))[::-1], [tx["model"][s["setting"]["model"]] for s in summary])
    ax.grid(axis="y", visible=False)
    ax.set_xlabel(tx["axis"]["f5_x"])
    ax.legend(fontsize=7.5, frameon=False, loc="lower right")
    fig.tight_layout()
    return fig


def f6_derm_classes(lang: str) -> plt.Figure:
    tx = text(lang)
    summary = load(DERM_SUMMARY)
    fig, ax = plt.subplots(figsize=(8, 3))
    width = 0.8 / len(summary)
    for i, (s, colour) in enumerate(zip(summary, (VERMILLION, BLUE, SKY))):
        rec = s["per_class_recall"]
        xs = [c + (i - (len(summary) - 1) / 2) * width for c in range(len(DERM_CLASSES))]
        ax.bar(xs, [rec[c]["mean"] for c in DERM_CLASSES], width, color=colour,
               yerr=[rec[c]["sd"] for c in DERM_CLASSES], error_kw={"lw": 0.8, "capsize": 1.5},
               label=tx["model"][s["setting"]["model"]])
    ax.set_xticks(range(len(DERM_CLASSES)), DERM_CLASSES)
    ax.grid(axis="x", visible=False)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel(tx["axis"]["f6_y"])
    # Above the axes, so long (Greek) model names never cover the bars.
    ax.legend(fontsize=7.5, frameon=False, ncols=3, loc="lower left", bbox_to_anchor=(0, 1.0))
    fig.tight_layout()
    return fig


def confusion_shares(held: dict) -> list[list[float]]:
    """Confusion matrix rows (true class) as shares of that class's test images; the diagonal is recall."""
    assert tuple(held["classes"]) == DERM_CLASSES
    return [[n / sum(row) for n in row] for row in held["metrics"]["confusion_matrix"]]


def f9_derm_confusion(lang: str) -> plt.Figure:
    tx = text(lang)
    held = load(DERM_HOLDOUT)
    shares, counts = confusion_shares(held), held["metrics"]["confusion_matrix"]
    fig, ax = plt.subplots(figsize=(5.4, 4.4))
    im = ax.imshow(shares, cmap="Blues", vmin=0, vmax=1)  # one hue, light (0) to dark (1)
    for i, row in enumerate(shares):
        for j, v in enumerate(row):
            if counts[i][j]:
                ax.text(j, i, f"{number(v, 2, lang)}\n({counts[i][j]})", ha="center", va="center", fontsize=6.5,
                        color="white" if v > 0.5 else "#1a1a1a")
    ax.set_xticks(range(len(DERM_CLASSES)), DERM_CLASSES)
    ax.set_yticks(range(len(DERM_CLASSES)), DERM_CLASSES)
    ax.grid(False)
    ax.set_xlabel(tx["axis"]["f9_x"])
    ax.set_ylabel(tx["axis"]["f9_y"])
    bar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    bar.set_label(tx["axis"]["f9_bar"])
    fig.tight_layout()
    return fig


# ── COVID-19 ─────────────────────────────────────────────────────────────────

def f8_covid(lang: str) -> plt.Figure:
    tx = text(lang)
    r = load(COVID_REPORT)
    countries = list(r["analyses"]["primary"].items())
    fig, axes = plt.subplots(1, len(countries), figsize=(10.5, 2.9), sharey=True)
    models = list(dict.fromkeys(f["model"] for _, a in countries for f in a["forecast"]))
    # SES selected alpha = 1 at every origin, so it equals naive: draw naive thick and black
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
    for ax, (code, a) in zip(axes, countries):
        for model in models:
            pts = sorted((f["h"], f["mase"]) for f in a["forecast"]
                         if f["model"] == model and f["mase"] is not None)
            label = tx["model"].get(model, model) + (
                tx["w"]["same_as_naive"] if model == "ses" and same_as_naive else "")
            ax.plot([h for h, _ in pts], [m for _, m in pts], "-o", ms=3, label=label, **style[model])
        ax.axhline(1, color=GREY, ls="--", lw=0.8)
        ax.set_yscale("log")
        ax.set_title(tx["country"][code])
        ax.set_xlabel(tx["axis"]["f8_x"])
        ax.set_xticks(sorted({f["h"] for f in a["forecast"]}))
    axes[0].set_ylabel(tx["axis"]["f8_y"])
    axes[-1].legend(fontsize=7, frameon=False, loc="center left", bbox_to_anchor=(1.02, 0.5))
    fig.tight_layout()
    return fig


def all_figures(lang: str = "en") -> list[Figure]:
    tx = text(lang)["figures"]
    citation = load(COVID_REPORT)["citation"]
    d5 = [d5_path(ds) for ds in DATASETS]
    spec = [
        ("F1", "d5_pr_auc", f1_pr_auc, d5),
        ("F2", "d5_paired_vs_logreg", f2_paired, d5),
        ("F3", "shap_top_features", f3_shap, [shap_path(ds) for ds in DATASETS]),
        ("F4", "d5_calibration", f4_calibration, d5),
        ("F5", "derm_cv_folds", f5_derm_folds, [DERM_SUMMARY]),
        ("F6", "derm_class_recall", f6_derm_classes, [DERM_SUMMARY]),
        ("F7", "bmi_bands", f7_bmi_bands, [descriptive_path(ds) for ds in _with_bmi()]),
        ("F8", "covid_mase", f8_covid, [COVID_REPORT]),
        ("F9", "derm_test_confusion", f9_derm_confusion, [DERM_HOLDOUT]),
    ]
    return [Figure(fid, slug, tx[fid][0], tx[fid][1].format(citation=citation), partial(draw, lang), sources, lang)
            for fid, slug, draw, sources in spec]
