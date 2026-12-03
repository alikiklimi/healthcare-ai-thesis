"""WP11 reproducibility audit of the committed result records (no data needed).

Checks every JSON record under ``machine-learning/{diabetes,covid}/results`` against
the artifact contract in ``docs/claude/ML_EXPERIMENTAL_PROTOCOL.md``:

* provenance: a code commit that exists in this repository's history, ``dirty`` false,
  library versions recorded;
* data: one dataset checksum per dataset, equal to the frozen split's and listed in
  ``docs/claude/DATASET_REGISTRY.md``;
* split: every record's development/test fingerprints equal the frozen split file;
* links: D5 → its CV record, SHAP → its D5 record, model card and app summary → the
  same D5 record; each JSON record has its Markdown report.

Writes ``docs/reproducibility/AUDIT.md`` (deterministic, so a test can keep it in sync).

Usage (from machine-learning/reporting):
    PYTHONPATH=src python -m thesis_report.audit [--check]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
ML = REPO_ROOT / "machine-learning"
REGISTRY = REPO_ROOT / "docs" / "claude" / "DATASET_REGISTRY.md"
APP_SUMMARY = REPO_ROOT / "frontend" / "src" / "results" / "diabetesResults.json"
DEFAULT_OUT = REPO_ROOT / "docs" / "reproducibility" / "AUDIT.md"
SEED = 20261130


@dataclass
class Row:
    record: str
    kind: str
    commit: str
    checks: dict[str, bool | None] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return all(v is not False for v in self.checks.values())


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(REPO_ROOT), *args], capture_output=True, text=True)


def commit_in_history(sha: str) -> bool:
    """The commit exists and is reachable from HEAD (so it was merged, not a lost branch)."""
    return bool(sha) and _git("merge-base", "--is-ancestor", sha, "HEAD").returncode == 0


def _rel(p: Path) -> str:
    return p.relative_to(REPO_ROOT).as_posix() if p.is_relative_to(REPO_ROOT) else p.as_posix()


def _provenance(row: Row, rec: dict, env_key: str | None = "environment") -> None:
    git = rec.get("git") or {}
    row.commit = (git.get("commit") or "")[:10]
    row.checks["commit in history"] = commit_in_history(git.get("commit") or "")
    row.checks["clean tree"] = git.get("dirty") is False
    if env_key is not None:
        env = rec.get(env_key) or {}
        row.checks["versions recorded"] = bool(env.get("python")) and len(env) >= 3


def _split_matches(row: Row, split: dict | None, frozen: dict) -> None:
    if split is None:
        row.checks["frozen split"] = None
        return
    row.checks["frozen split"] = (split.get("dev_fingerprint") == frozen["dev_fingerprint"]
                                  and split.get("test_fingerprint") == frozen["test_fingerprint"])


def audit_diabetes(results: Path, registry_text: str) -> tuple[list[Row], list[str]]:
    rows, problems = [], []
    app = json.loads(APP_SUMMARY.read_text()) if APP_SUMMARY.is_file() else {"datasets": []}
    app_d5 = {d["id"]: d["records"]["d5"] for d in app["datasets"]}
    for ds_dir in sorted(p for p in results.iterdir() if p.is_dir()):
        ds = ds_dir.name
        frozen = json.loads((ds_dir / f"split_seed{SEED}.json").read_text())
        sha = frozen["dataset_sha256"]
        if sha not in registry_text:
            problems.append(f"{ds}: dataset sha256 {sha[:12]}… is not listed in DATASET_REGISTRY.md")
        d5 = json.loads((ds_dir / f"final_test_seed{SEED}.json").read_text())
        cv_used = d5["cv_selected"]["cv_record"] if d5.get("cv_selected") else None

        def common(row: Row, rec: dict, path: Path, env_key: str | None = "environment") -> None:
            _provenance(row, rec, env_key)
            ds_sha = (rec.get("dataset") or {}).get("sha256")
            row.checks["dataset checksum"] = ds_sha == sha if ds_sha else None
            _split_matches(row, rec.get("split"), frozen)
            row.checks["markdown report"] = path.with_suffix(".md").is_file()
            rows.append(row)

        for path in sorted(ds_dir.glob(f"{ds}-*.json")):
            rec = json.loads(path.read_text())
            row = Row(_rel(path), "development CV", "")
            row.notes.append("used by D5" if rec["run_id"] == cv_used else "superseded (not used by D5)")
            common(row, rec, path)
        path = ds_dir / f"final_test_seed{SEED}.json"
        row = Row(_rel(path), "D5 final test", "")
        row.checks["CV record exists"] = cv_used is not None and (ds_dir / f"{cv_used}.json").is_file()
        row.checks["scores file exists"] = (ds_dir / d5["test_scores_file"]).is_file()
        common(row, d5, path)
        path = ds_dir / f"shap_dev_seed{SEED}.json"
        if path.is_file():
            rec = json.loads(path.read_text())
            row = Row(_rel(path), "SHAP (dev rows)", "")
            row.checks["links D5"] = rec.get("d5_record") == d5["run_id"]
            common(row, rec, path)
        path = ds_dir / f"descriptive_dev_seed{SEED}.json"
        if path.is_file():
            rec = json.loads(path.read_text())
            row = Row(_rel(path), "descriptive (dev rows)", "")
            row.notes.append("library versions not recorded (known gap; counts only, no model)")
            common(row, rec, path, env_key=None)
        card = ds_dir / f"model_card_seed{SEED}.md"
        row = Row(_rel(card), "model card", "")
        row.checks["links D5"] = card.is_file() and d5["run_id"] in card.read_text()
        rows.append(row)
        if ds in app_d5 and app_d5[ds] != d5["run_id"]:
            problems.append(f"{ds}: app summary points to {app_d5[ds]}, not {d5['run_id']}")
    return rows, problems


def audit_covid(results: Path, registry_text: str) -> tuple[list[Row], list[str]]:
    path = results / "who_weekly_report.json"
    rec = json.loads(path.read_text())
    row = Row(_rel(path), "WHO forecasting (W2/W3)", "")
    _provenance(row, rec)
    row.checks["dataset checksum"] = rec["data"]["sha256"] in registry_text
    row.checks["markdown report"] = path.with_suffix(".md").is_file()
    row.checks["forecasts file exists"] = (results / "forecasts.csv.gz").is_file()
    return [row], []


def run_audit() -> tuple[list[Row], list[str]]:
    registry_text = REGISTRY.read_text()
    rows, problems = audit_diabetes(ML / "diabetes" / "results", registry_text)
    r, p = audit_covid(ML / "covid" / "results" / "who_weekly", registry_text)
    return rows + r, problems + p


CHECK_ORDER = ("commit in history", "clean tree", "versions recorded", "dataset checksum", "frozen split",
               "markdown report", "CV record exists", "scores file exists", "forecasts file exists", "links D5")


def render(rows: list[Row], problems: list[str]) -> str:
    mark = {True: "✓", False: "✗", None: "–"}
    failed = [r for r in rows if not r.ok]
    out = ["# Reproducibility audit (generated)", "",
           "Generated by `machine-learning/reporting` (`python -m thesis_report.audit`) from the committed records "
           "only; no data are read. Checks follow the artifact contract in `docs/claude/ML_EXPERIMENTAL_PROTOCOL.md`. "
           "✓ pass, ✗ fail, – not applicable.", "",
           f"**Result:** {len(rows)} records, {len(failed)} failing, {len(problems)} cross-record problems.", "",
           "This audit shows that each record is traceable (code, data, split, links). It does not show that the "
           "numbers reproduce; see `RERUN.md` for the re-execution check.", ""]
    used = [c for c in CHECK_ORDER if any(c in r.checks for r in rows)]
    out.append("| Record | Kind | Code | " + " | ".join(used) + " | Notes |")
    out.append("|" + "---|" * (len(used) + 4))
    for r in rows:
        cells = [mark[r.checks.get(c)] if c in r.checks else "–" for c in used]
        out.append(f"| `{r.record}` | {r.kind} | `{r.commit}` | " + " | ".join(cells) + f" | {'; '.join(r.notes)} |")
    out += ["", "## Cross-record problems", ""] + ([f"- {p}" for p in problems] or ["None."])
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WP11 reproducibility audit (records only)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--check", action="store_true", help="fail if the committed report is out of date")
    args = parser.parse_args(argv)
    rows, problems = run_audit()
    text = render(rows, problems)
    if args.check:
        if not args.out.is_file() or args.out.read_text() != text:
            print(f"error: {args.out} is out of date; regenerate it", file=sys.stderr)
            return 1
    else:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text)
        print(f"wrote {args.out}")
    bad = [r.record for r in rows if not r.ok]
    for b in bad:
        print(f"FAIL {b}", file=sys.stderr)
    for p in problems:
        print(f"PROBLEM {p}", file=sys.stderr)
    return 1 if bad or problems else 0


if __name__ == "__main__":
    sys.exit(main())
