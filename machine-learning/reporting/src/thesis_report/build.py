"""WP11 part B: write the dissertation tables and figures to ``docs/thesis/``.

Outputs (all regenerated from committed records; no data, no rescoring), in English
and Greek (Greek under ``el/``; same numbers, Greek text and decimal comma):
  docs/thesis/[el/]tables/<id>_<slug>.md / .csv   (Greek CSV uses ';' as separator)
  docs/thesis/[el/]figures/<id>_<slug>.png / .svg
  docs/thesis/[el/]README.md   index with titles, captions and sources
  docs/thesis/MANIFEST.json    every output → its source records (path, SHA-256, run id, commit)

``--check`` regenerates the text outputs (tables, READMEs, manifest) in memory and fails if
the committed files differ, so they cannot drift from the records. Figure images are not
byte-compared (rendering can differ slightly between platforms).

Usage (from machine-learning/reporting):
    PYTHONPATH=src python -m thesis_report.build [--check] [--out DIR]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from thesis_report.i18n import LANGS, t as text
from thesis_report.tables import REPO_ROOT, Table, all_tables, rel, source

DEFAULT_OUT = REPO_ROOT / "docs" / "thesis"
PREFIX = {"en": "", "el": "el/"}


def _sources_md(paths: list[Path]) -> str:
    return ", ".join(f"`{rel(p)}`" for p in paths)


def render_readme(lang: str, tables: list[Table], figures: list) -> str:
    r = text(lang)["readme"]
    lines = [f"# {r['title']}", "", r["intro"], "", r["other"], "", f"## {r['tables']}", ""]
    for t in tables:
        lines += [f"### {t.id}. {t.title}", "",
                  f"[Markdown](tables/{t.stem}.md) · [CSV](tables/{t.stem}.csv)", "",
                  t.caption, "", f"{r['sources']}: {_sources_md(t.sources)}", ""]
    lines += [f"## {r['figures']}", ""]
    for f in figures:
        lines += [f"### {f.id}. {f.title}", "",
                  f"![{f.title}](figures/{f.stem}.png)", "",
                  f"[PNG](figures/{f.stem}.png) · [SVG](figures/{f.stem}.svg)", "",
                  f.caption, "", f"{r['sources']}: {_sources_md(f.sources)}", ""]
    return "\n".join(lines)


def render_text(content: dict[str, tuple[list[Table], list]]) -> dict[str, str]:
    """All text outputs for every language, keyed by path relative to the output folder."""
    files: dict[str, str] = {}
    manifest: dict = {"generator": "machine-learning/reporting: python -m thesis_report.build",
                      "languages": list(content), "tables": [], "figures": []}
    for lang, (tables, figures) in content.items():
        p = PREFIX[lang]
        for t in tables:
            files[f"{p}tables/{t.stem}.md"] = t.markdown()
            files[f"{p}tables/{t.stem}.csv"] = t.csv()
            manifest["tables"].append({"id": t.id, "lang": lang, "title": t.title,
                                       "files": [f"{p}tables/{t.stem}.md", f"{p}tables/{t.stem}.csv"],
                                       "sources": [source(s) for s in t.sources]})
        for f in figures:
            manifest["figures"].append({"id": f.id, "lang": lang, "title": f.title,
                                        "files": [f"{p}figures/{f.stem}.png", f"{p}figures/{f.stem}.svg"],
                                        "sources": [source(s) for s in f.sources]})
        files[f"{p}README.md"] = render_readme(lang, tables, figures)
    files["MANIFEST.json"] = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    return files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--check", action="store_true",
                        help="fail if the committed text outputs differ from a fresh build")
    args = parser.parse_args(argv)

    from thesis_report.figures import all_figures  # matplotlib only needed from here

    content = {lang: (all_tables(lang), all_figures(lang)) for lang in LANGS}
    files = render_text(content)
    figure_files = [(PREFIX[lang], f) for lang, (_, figs) in content.items() for f in figs]

    if args.check:
        stale = [name for name, body in files.items()
                 if not (args.out / name).is_file() or (args.out / name).read_text() != body]
        stale += [f"{p}figures/{f.stem}.{ext}" for p, f in figure_files for ext in ("png", "svg")
                  if not (args.out / f"{p}figures" / f"{f.stem}.{ext}").is_file()]
        if stale:
            print("Out of date (run python -m thesis_report.build):\n  " + "\n  ".join(stale), file=sys.stderr)
            return 1
        print(f"{len(files)} text outputs up to date; {2 * len(figure_files)} figure files present.")
        return 0

    for lang in LANGS:
        for sub in ("tables", "figures"):
            (args.out / f"{PREFIX[lang]}{sub}").mkdir(parents=True, exist_ok=True)
    for name, body in files.items():
        (args.out / name).write_text(body)
    for p, f in figure_files:
        f.save(args.out / f"{p}figures")
    n_tables = sum(len(tabs) for tabs, _ in content.values())
    print(f"Wrote {n_tables} tables and {len(figure_files)} figures ({', '.join(LANGS)}), "
          f"READMEs and MANIFEST.json to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
