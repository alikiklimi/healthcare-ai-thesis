"""WP11 part B: dissertation tables from the committed result records (no data needed).

Every number is read from a committed record; nothing is recomputed from data and no
test row is rescored. Each table carries the records it came from, so every claim in
the dissertation can be traced to a run (roadmap, weeks 21–22). Tables are produced in
English and Greek (``i18n.py``); the numbers are identical, only the text and number
format differ.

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

from thesis_report.i18n import decimal_text, integer, interval_sep, number, t as text

REPO_ROOT = Path(__file__).resolve().parents[4]
ML = REPO_ROOT / "machine-learning"
DIABETES = ML / "diabetes" / "results"
DERM = ML / "dermatology" / "results" / "ham10000"
COVID = ML / "covid" / "results" / "who_weekly"
SEED = 20261130

DATASETS = ("cdc_binary", "early_stage", "pima")
METRIC_LABEL = {"pr_auc": "PR-AUC", "roc_auc": "ROC-AUC"}
DERM_CLASSES = ("akiec", "bcc", "bkl", "df", "mel", "nv", "vasc")

# English labels, kept as module constants for callers and tests.
DATASET_LABEL = text("en")["dataset"]
MODEL_LABEL = text("en")["model"]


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
DERM_HOLDOUT = DERM / "holdout_isic2018.json"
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


def country_code(report: dict, name: str) -> str:
    return next(code for code, a in report["analyses"]["primary"].items() if a["descriptive"]["country"] == name)


# ── formatting ───────────────────────────────────────────────────────────────

class Fmt:
    """Number formats for one language (English: 0.433 [0.421, 0.445]; Greek: 0,433 [0,421· 0,445])."""

    def __init__(self, lang: str = "en"):
        self.lang = lang

    def f3(self, x: float | None) -> str:
        return "—" if x is None else number(x, 3, self.lang)

    def signed(self, x: float) -> str:
        return number(x, 3, self.lang, signed=True)

    def int(self, n: int) -> str:
        return integer(n, self.lang)

    def ci(self, m: dict | None, signed: bool = False) -> str:
        """Point estimate with its 95% interval; '—' if missing."""
        if not m or m.get("point") is None:
            return "—"
        f = self.signed if signed else self.f3
        if m.get("lo") is None or m.get("hi") is None:
            return f(m["point"])
        return f"{f(m['point'])} [{f(m['lo'])}{interval_sep(self.lang)}{f(m['hi'])}]"

    def mean_sd(self, m: dict) -> str:
        return f"{self.f3(m['mean'])} ± {self.f3(m['sd'])}"

    def pct_ci(self, p: float | None, lo: float | None, hi: float | None) -> str:
        if p is None:
            return text(self.lang)["w"]["suppressed"]
        n = lambda x: number(100 * x, 1, self.lang)  # noqa: E731
        return f"{n(p)}% [{n(lo)}{interval_sep(self.lang)}{n(hi)}]"

    def g(self, x: float, sig: int = 4) -> str:
        return decimal_text(f"{x:.{sig}g}", self.lang)


# English formatting helpers, kept for callers and tests.
_EN = Fmt("en")
f3, signed, ci, mean_sd = _EN.f3, _EN.signed, _EN.ci, _EN.mean_sd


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
    lang: str = "en"

    @property
    def stem(self) -> str:
        return f"{self.id}_{self.slug}"

    def markdown(self) -> str:
        out = [f"# {self.id}. {self.title}", "", self.caption, ""]
        out.append("| " + " | ".join(self.columns) + " |")
        out.append("|" + "|".join("---" for _ in self.columns) + "|")
        out += ["| " + " | ".join(cell.replace("|", "\\|") for cell in row) + " |" for row in self.rows]
        label = text(self.lang)["readme"]["sources"]
        out += ["", f"{label}: " + ", ".join(f"`{rel(s)}`" for s in self.sources), ""]
        return "\n".join(out)

    def csv(self) -> str:
        buf = io.StringIO()
        # Greek numbers contain commas, so the Greek CSV uses ';' (what Greek-locale Excel expects).
        writer = csv.writer(buf, lineterminator="\n", delimiter=";" if self.lang == "el" else ",")
        writer.writerow(self.columns)
        writer.writerows(self.rows)
        return buf.getvalue()


def _table(tid: str, slug: str, lang: str, rows: list[list[str]], sources: list[Path],
           extra_columns: list[str] | None = None, **fmt) -> Table:
    title, caption, columns = text(lang)["tables"][tid]
    return Table(tid, slug, title.format(**fmt), caption.format(**fmt), columns + (extra_columns or []),
                 rows, sources, lang)


# ── tables ───────────────────────────────────────────────────────────────────

def t1_datasets(lang: str = "en") -> Table:
    tx, f = text(lang), Fmt(lang)
    w = tx["w"]
    rows, sources = [], []
    for ds in DATASETS:
        p = d5_path(ds)
        r = load(p)
        sources.append(p)
        rows.append([
            tx["dataset"][ds], w["binary_task"], tx["role"][ds],
            f.int(r["split"]["n_dev"]), f.int(r["split"]["n_test"]),
            f"{number(100 * r['dataset']['test_prevalence'], 1, lang)}%",
            w["grouped_dup"] if r["split"]["group_duplicates"] else w["no"],
        ])
    split, held = load(DERM_SPLIT), load(DERM_HOLDOUT)
    sources += [DERM_SPLIT, DERM_HOLDOUT]
    rows.append([
        "HAM10000", w["derm_task"], w["derm_role"], w["images"].format(n=f.int(split["n_images"])),
        w["derm_test"].format(n=f.int(held["n_images"])), "—",
        w["grouped_lesion"].format(groups=f.int(split["n_groups"]), folds=split["n_folds"]),
    ])
    return _table("T1", "datasets", lang, rows, sources)


def t2_d5_results(lang: str = "en") -> Table:
    tx, f = text(lang), Fmt(lang)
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
                tx["dataset"][ds],
                tx["model"][res["model"]] + (" ★" if res["model"] == sel else ""),
                f.f3(cv.get(res["model"])),
                f.ci(m["pr_auc"]), f.ci(m["roc_auc"]), f.ci(m.get("brier")),
                f.f3(cal.get("ece")),
            ])
    return _table("T2", "d5_test_results", lang, rows, sources)


def t3_paired(lang: str = "en") -> Table:
    tx, f = text(lang), Fmt(lang)
    rows, sources = [], []
    for ds in DATASETS:
        p = d5_path(ds)
        r = load(p)
        sources.append(p)
        for d in r["paired_vs_baseline"]:
            excludes_zero = d["lo"] is not None and (d["lo"] > 0 or d["hi"] < 0)
            rows.append([
                tx["dataset"][ds], tx["model"][d["a"]], METRIC_LABEL[d["metric"]],
                f.ci(d, signed=True),
                tx["w"]["yes"] if excludes_zero else tx["w"]["no"],
            ])
    return _table("T3", "paired_vs_logreg", lang, rows, sources)


def t4_policies(lang: str = "en") -> Table:
    tx, f = text(lang), Fmt(lang)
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
                tx["dataset"][ds], tx["model"][sel], tx["policy"][pol],
                "predict" if pol == "default" else f.g(pr["threshold"]),
                f.ci(m["recall"]), f.ci(m["specificity"]), f.ci(m["precision"]), f.ci(m["f1"]),
            ])
    return _table("T4", "threshold_policies", lang, rows, sources)


def t5_shap(lang: str = "en", top: int = 10) -> Table:
    tx, f = text(lang), Fmt(lang)
    rows, sources = [], []
    for ds in DATASETS:
        p = shap_path(ds)
        s = load(p)
        sources.append(p)
        m = next(x for x in s["models"] if x["role"] == "CV-selected")
        st = m["stability"]
        for feat in m["features"][:top]:
            rows.append([
                tx["dataset"][ds], tx["model"][m["model"]], str(feat["rank"]), feat["feature"],
                f.ci({"point": feat["mean_abs_shap"], "lo": feat["mean_abs_lo"], "hi": feat["mean_abs_hi"]}),
                f.signed(feat["mean_shap"]),
                number(st["importance_rank_corr"], 2, lang),
            ])
    return _table("T5", "shap_top_features", lang, rows, sources, top=top)


def t6_derm_cv(lang: str = "en") -> Table:
    tx, f = text(lang), Fmt(lang)
    rows = []
    for s in load(DERM_SUMMARY):
        st, m = s["setting"], s["metrics"]
        rows.append([
            tx["model"][st["model"]], f.g(st["lr"]), f"{st['epochs']} / {st['patience']}",
            f.mean_sd(m["balanced_accuracy"]), f.mean_sd(m["macro_f1"]), f.mean_sd(m["macro_auroc_ovr"]),
            f.mean_sd(m["accuracy"]), ", ".join(str(e) for e in s["best_epochs"]),
        ])
    return _table("T6", "derm_cv", lang, rows, [DERM_SUMMARY])


def t7_derm_classes(lang: str = "en") -> Table:
    tx, f = text(lang), Fmt(lang)
    rows = [
        [tx["model"][s["setting"]["model"]], *(f.mean_sd(s["per_class_recall"][c]) for c in DERM_CLASSES)]
        for s in load(DERM_SUMMARY)
    ]
    return _table("T7", "derm_class_recall", lang, rows, [DERM_SUMMARY], extra_columns=list(DERM_CLASSES))


def t8_descriptive(lang: str = "en") -> Table:
    tx, f = text(lang), Fmt(lang)
    w = tx["w"]
    rows, sources = [], []
    for ds in DATASETS:
        p = descriptive_path(ds)
        d = load(p)
        sources.append(p)
        tabs = d["tables"]
        o = tabs["overall"]
        rows.append([tx["dataset"][ds], w["All"], w["all"], f.int(o["n"]), f.pct_ci(o["proportion"], o["lo"], o["hi"])])
        for kind, key in (("Age", "by_age"), ("BMI", "by_bmi")):
            for b in tabs.get(key) or []:
                n = b["n"] if isinstance(b["n"], str) else f.int(b["n"])
                rows.append([tx["dataset"][ds], w[kind], decimal_text(b["band"], lang), n,
                             f.pct_ci(b["proportion"], b["lo"], b["hi"])])
    return _table("T8", "age_bmi_prevalence", lang, rows, sources)


def t9_covid(lang: str = "en") -> Table:
    tx, f = text(lang), Fmt(lang)
    r = load(COVID_REPORT)
    rows = []
    for code, a in r["analyses"]["primary"].items():
        for fc in a["forecast"]:
            diff = ("—" if fc["diff_mae_log_vs_naive"] is None else
                    f.ci({"point": fc["diff_mae_log_vs_naive"], "lo": fc["diff_lo"], "hi": fc["diff_hi"]},
                         signed=True))
            rows.append([
                tx["country"][code], str(fc["h"]), tx["model"].get(fc["model"], fc["model"]),
                str(fc["n_origins"]), f.f3(fc["mae_log"]),
                "n/a" if fc["mase"] is None else number(fc["mase"], 2, lang), diff,
            ])
    return _table("T9", "covid_forecasts", lang, rows, [COVID_REPORT], citation=r["citation"])


def _est(m: dict) -> dict:
    """A hold-out metric ({value, lo, hi}) in the shape ``Fmt.ci`` reads."""
    return {"point": m["value"], "lo": m["lo"], "hi": m["hi"]}


def final_derm_cv_setting(held: dict) -> dict:
    """The CV summary entry of the setting the final model was refit with (decision #41)."""
    p = held["protocol"]
    (s,) = [s for s in load(DERM_SUMMARY)
            if s["setting"]["model"] == p["model"] and abs(s["setting"]["lr"] - p["lr"]) < 1e-12]
    return s


def t10_derm_test(lang: str = "en") -> Table:
    tx, f = text(lang), Fmt(lang)
    held = load(DERM_HOLDOUT)
    m = held["metrics"]
    cv = final_derm_cv_setting(held)
    rows = [[
        tx["model"][held["protocol"]["model"]], f.mean_sd(cv["metrics"]["balanced_accuracy"]),
        f.ci(_est(m["balanced_accuracy"])), f.ci(_est(m["macro_f1"])), f.ci(_est(m["macro_auroc_ovr"])),
        f.ci(_est(m["accuracy"])), f"{f.int(held['n_images'])} / {f.int(held['n_lesions'])}",
    ]]
    return _table("T10", "derm_test", lang, rows, [DERM_HOLDOUT, DERM_SUMMARY],
                  n_train=f.int(held["refit"]["n_train"]), n_boot=f.int(held["bootstrap"]["n_boot"]),
                  excluded=", ".join(held["excluded_images"]))


def t11_derm_test_classes(lang: str = "en") -> Table:
    f = Fmt(lang)
    m = load(DERM_HOLDOUT)["metrics"]
    rows = [[c, f.int(m["support"][c]), f.ci(_est(m["recall"][c])), f.ci(_est(m["precision"][c]))]
            for c in DERM_CLASSES]
    return _table("T11", "derm_test_classes", lang, rows, [DERM_HOLDOUT])


TABLES = (t1_datasets, t2_d5_results, t3_paired, t4_policies, t5_shap,
          t6_derm_cv, t7_derm_classes, t8_descriptive, t9_covid, t10_derm_test, t11_derm_test_classes)


def all_tables(lang: str = "en") -> list[Table]:
    return [make(lang) for make in TABLES]
