"""WP11 re-execution check: re-run committed experiments and compare with the records.

Runs the frozen procedures again, with the same seeds, into a scratch folder (never
into ``results/``), then compares the new records with the committed ones after
removing fields that must differ (run ids, timestamps, code commit, durations).
Needs the raw data (see ``docs/claude/DATASET_REGISTRY.md``) and a clean tree.

The D5 re-run recomputes test scores that were already reported once. It repeats the
identical frozen procedure only to check reproduction: nothing is selected, tuned or
changed from its output.

Usage (from machine-learning/reporting; small datasets by default):
    PYTHONPATH=src python -m thesis_report.rerun --data-root ../../data/raw --work /tmp/rerun
    PYTHONPATH=src python -m thesis_report.rerun --data-root … --work … --datasets cdc_binary --no-covid
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
ML = REPO_ROOT / "machine-learning"
DEFAULT_OUT = REPO_ROOT / "docs" / "reproducibility"
SEED = 20261130
# Fields that identify a run rather than describe its result.
VOLATILE = {"run_id", "started_utc", "finished_utc", "created_utc", "git", "environment", "cv_record", "d5_record",
            "test_scores_file",
            # dermatology: the code commit inside the hold-out's refit block, and the weights path (it contains
            # the run id). The weights themselves are compared through `weights_sha256`.
            "commit", "weights_file"}


def volatile(key: str) -> bool:
    return key in VOLATILE or key.endswith("seconds")  # wall-clock timings


def strip(obj):
    if isinstance(obj, dict):
        return {k: strip(v) for k, v in obj.items() if not volatile(k)}
    if isinstance(obj, list):
        return [strip(v) for v in obj]
    return obj


def compare(a, b, path: str = "", out: list | None = None) -> list[tuple[str, object, object]]:
    """All differences between two JSON values; numbers must be exactly equal."""
    out = [] if out is None else out
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append((f"{path}.{k}", a.get(k, "<missing>"), b.get(k, "<missing>")))
            else:
                compare(a[k], b[k], f"{path}.{k}", out)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append((f"{path}[len]", len(a), len(b)))
        for i, (x, y) in enumerate(zip(a, b)):
            compare(x, y, f"{path}[{i}]", out)
    elif isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b):
        pass
    elif a != b:
        out.append((path, a, b))
    return out


def _number(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def max_relative_difference(diffs: list[tuple[str, object, object]]) -> float | None:
    """Largest |a - b| / max(|a|, |b|) over the differences, or None if any difference is not a changed number
    (missing field, changed list length, text, boolean). Reported for context only: the verdict stays exact."""
    worst = 0.0
    for field, x, y in diffs:
        if field.endswith("[len]") or not (_number(x) and _number(y)):
            return None
        scale = max(abs(x), abs(y))
        worst = max(worst, abs(x - y) / scale if scale else 0.0)
    return worst


def gz_text(path: Path) -> str:
    with gzip.open(path, "rt", newline="") as fh:
        return fh.read()


def check(label: str, committed: Path, new: Path, files: dict[str, tuple[Path, Path]] | None = None) -> dict:
    a, b = json.loads(committed.read_text()), json.loads(new.read_text())
    diffs = compare(strip(a), strip(b))
    head = a if isinstance(a, dict) else {}  # some records (e.g. the dermatology CV summary) are lists
    entry = {"check": label, "committed": committed.relative_to(REPO_ROOT).as_posix(),
             "committed_code": (head.get("git") or (head.get("provenance") or {}).get("git") or {}).get("commit", "")[:10],
             "identical": not diffs, "n_differences": len(diffs),
             "max_relative_difference": max_relative_difference(diffs),
             "first_differences": [{"field": f, "committed": x, "rerun": y} for f, x, y in diffs[:10]]}
    for name, (fa, fb) in (files or {}).items():
        same = gz_text(fa) == gz_text(fb)
        entry[f"{name}_identical"] = same
        entry["identical"] = entry["identical"] and same
    return entry


def rerun_diabetes(ds: str, data_root: Path, work: Path, log, clean: bool = True) -> list[dict]:
    sys.path.insert(0, str(ML / "diabetes" / "src"))
    from diabetes_ml import benchmark, descriptive, explain, final_eval

    committed = ML / "diabetes" / "results" / ds
    out = work / "diabetes"
    log(f"[{ds}] development CV")
    cv_path = benchmark.run_dataset(ds, data_root, out, n_jobs=2)
    frozen_split = json.loads((committed / f"split_seed{SEED}.json").read_text())
    new_split = json.loads((out / ds / f"split_seed{SEED}.json").read_text())
    entries = [{"check": f"{ds}: frozen split", "committed": f"machine-learning/diabetes/results/{ds}/split_seed{SEED}.json",
                "identical": strip(frozen_split) == strip(new_split), "n_differences": 0, "first_differences": []}]
    pinned = final_eval.CV_RECORDS[ds]
    entries.append(check(f"{ds}: development CV", committed / f"{pinned}.json", cv_path))
    log(f"[{ds}] D5 (identical frozen procedure, reproduction only)")
    d5_path = final_eval.run_dataset(ds, data_root, out, cv_record=json.loads(cv_path.read_text())["run_id"],
                                     require_clean=clean, log=lambda s: None)
    d5_new, d5_old = json.loads(d5_path.read_text()), json.loads((committed / f"final_test_seed{SEED}.json").read_text())
    entries.append(check(f"{ds}: D5 final test", committed / f"final_test_seed{SEED}.json", d5_path,
                         {"test_scores": (committed / d5_old["test_scores_file"], d5_path.parent / d5_new["test_scores_file"])}))
    log(f"[{ds}] descriptive statistics")
    entries.append(check(f"{ds}: descriptive (dev rows)", committed / f"descriptive_dev_seed{SEED}.json",
                         descriptive.run_dataset(ds, data_root, out)))
    log(f"[{ds}] SHAP explanations")
    entries.append(check(f"{ds}: SHAP (dev rows)", committed / f"shap_dev_seed{SEED}.json",
                         explain.run_dataset(ds, data_root, out, require_clean=clean, log=lambda s: None)))
    return entries


def rerun_covid(data_root: Path, work: Path, log) -> list[dict]:
    sys.path.insert(0, str(ML / "covid" / "src"))
    from covid_ml import run

    committed = ML / "covid" / "results" / "who_weekly"
    log("[covid] WHO weekly forecasting")
    path = run.run_all(data_root, work / "covid", log=lambda *a: None)
    return [check("covid: WHO forecasting", committed / "who_weekly_report.json", path,
                  {"forecasts": (committed / "forecasts.csv.gz", path.parent / "forecasts.csv.gz")})]


def rerun_dermatology(data_root: Path, work: Path, log, clean: bool = True) -> list[dict]:
    """Frozen split, CV summary (from the committed fold records), the final refit and its ISIC 2018 evaluation.

    The 5-fold CV itself (~25 h CPU) is not repeated. The refit uses exactly the committed refit's settings; the
    test scores are recomputed once more in `work/`, as a reproduction check only (nothing is selected).
    Needs the dermatology environment (PyTorch); `data_root` is the folder that holds `ham10000/`.
    """
    sys.path.insert(0, str(ML / "dermatology" / "src"))
    from derm_ml import cv_summary, holdout, splits, train
    from derm_ml.data import load_metadata

    committed = ML / "dermatology" / "results" / "ham10000"
    root, out = Path(data_root) / "ham10000", work / "dermatology"
    log("[dermatology] frozen split")
    meta, sha = load_metadata(root)
    split_path, _ = splits.freeze_split(splits.build_record(meta, sha), out / "results")
    entries = [check("dermatology: frozen split", committed / split_path.name, split_path)]

    log("[dermatology] CV summary from the committed fold records")
    summaries = [cv_summary.summarize(cv_summary.select_records(committed / "runs", s), s) for s in cv_summary.CV_SETTINGS]
    cv_path = out / "cv_summary.json"
    cv_path.write_text(json.dumps(summaries, indent=2) + "\n")
    entries.append(check("dermatology: CV summary (committed fold records)", committed / "cv_summary.json", cv_path))

    held = json.loads((committed / "holdout_isic2018.json").read_text())
    refit_committed = committed / "runs" / f"{held['refit']['run_id']}.json"
    cfg = train.TrainConfig(**json.loads(refit_committed.read_text())["config"])
    log(f"[dermatology] final refit ({cfg.model}, {cfg.epochs} epochs; ~1.5 h on CPU)")
    refit_new = train.run(cfg, data_root=root, results_dir=out / "results", runs_dir=out / "runs", meta=meta,
                          metadata_sha=sha, log=log)
    entries.append(check("dermatology: final refit (incl. weights SHA-256)", refit_committed, refit_new))

    log("[dermatology] ISIC 2018 evaluation of the re-run refit (reproduction only)")
    held_new = holdout.evaluate(refit_new, data_root=root, results_dir=out / "results", runs_dir=out / "runs",
                                require_clean=clean, log=log)
    entries.append(check("dermatology: ISIC 2018 one-time evaluation", committed / "holdout_isic2018.json", held_new,
                         {"test_scores": (committed / held["scores_file"], held_new.parent / held["scores_file"])}))
    return entries


def current_git_state(dermatology_only: bool) -> dict:
    """Clean-tree check from the package that runs (the dermatology environment has no diabetes extras)."""
    package = "dermatology" if dermatology_only else "diabetes"
    sys.path.insert(0, str(ML / package / "src"))
    if dermatology_only:
        from derm_ml.train import git_state
    else:
        from diabetes_ml.final_eval import git_state
    return git_state()


def render(record: dict) -> str:
    out = [f"## Re-run {record['created_utc'][:10]} (code `{record['code'][:10]}`)", "",
           f"Datasets: {', '.join(record['datasets']) or 'none'}; COVID: {'yes' if record['covid'] else 'no'}; "
           f"Dermatology: {'yes' if record.get('dermatology') else 'no'}. "
           f"Python {record['python']}. Numbers must match exactly; only run ids, timestamps, code commit and "
           "timings (fields ending in `seconds`) are ignored.", "",
           "| Check | Committed record (code) | Result |", "|---|---|---|"]
    for e in record["checks"]:
        res = "identical" if e["identical"] else f"**differs** ({e['n_differences']} fields)"
        if not e["identical"] and e.get("max_relative_difference") is not None:
            res = (f"**differs** ({e['n_differences']} fields, numbers only; "
                   f"max relative difference {e['max_relative_difference']:.1e})")
        extra = [k.removesuffix("_identical") for k in e if k.endswith("_identical") and not e[k]]
        if extra:
            res += f"; {', '.join(extra)} file differs"
        out.append(f"| {e['check']} | `{e['committed'].rsplit('/', 1)[-1]}` (`{e.get('committed_code', '')}`) | {res} |")
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WP11 re-execution check")
    parser.add_argument("--data-root", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True, help="scratch folder for new outputs (not results/)")
    parser.add_argument("--datasets", nargs="*", default=["pima", "early_stage"])
    parser.add_argument("--no-covid", action="store_true")
    parser.add_argument("--dermatology", action="store_true",
                        help="also re-run the dermatology split, CV summary, refit (~1.5 h) and ISIC 2018 evaluation; "
                             "run with the dermatology environment's Python")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--dry-run", action="store_true",
                        help="development only: allow a dirty tree and write nothing to --out")
    args = parser.parse_args(argv)
    if args.work.resolve().is_relative_to(ML.resolve()):
        parser.error("--work must be outside machine-learning/ so committed results are never touched")
    git = current_git_state(dermatology_only=args.dermatology and not args.datasets and args.no_covid)
    if git["dirty"] is not False and not args.dry_run:
        print("error: commit your changes first; the re-run must come from a clean tree", file=sys.stderr)
        return 2
    checks = []
    for ds in args.datasets:
        checks += rerun_diabetes(ds, args.data_root, args.work, print, clean=not args.dry_run)
    if not args.no_covid:
        checks += rerun_covid(args.data_root, args.work, print)
    if args.dermatology:
        checks += rerun_dermatology(args.data_root, args.work, print, clean=not args.dry_run)
    if args.dry_run:
        print(json.dumps(checks, indent=1, default=str))
        return 0 if all(c["identical"] for c in checks) else 1
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    record = {"created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "code": git["commit"],
              "python": platform.python_version(), "datasets": args.datasets, "covid": not args.no_covid,
              "dermatology": args.dermatology,
              "checks": checks}
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / f"rerun-{stamp}.json").write_text(json.dumps(record, indent=1, default=str) + "\n")
    rerun_md = args.out / "RERUN.md"
    head = "# Re-execution checks (generated)\n\nEach section is one run of `python -m thesis_report.rerun`; the JSON next to this file has the details.\n\n"
    body = rerun_md.read_text().removeprefix(head) if rerun_md.is_file() else ""
    rerun_md.write_text(head + render(record) + ("\n" + body if body else ""))
    bad = [c["check"] for c in checks if not c["identical"]]
    print(f"wrote {rerun_md}; {len(checks) - len(bad)}/{len(checks)} identical")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
