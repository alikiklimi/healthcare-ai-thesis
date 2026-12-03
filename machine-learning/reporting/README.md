# Reporting (WP11)

Reproducibility checks over the committed result records. Tables and figures for the dissertation will be added in a follow-up PR.

- `thesis_report.audit`: records only, no data needed, standard library only. Checks every diabetes and COVID record against the artifact contract (commit in history, clean tree, library versions, dataset checksum, frozen split, links between records). Writes `docs/reproducibility/AUDIT.md`. Runs in CI.
- `thesis_report.rerun`: local only, needs the raw data and the diabetes/COVID packages' dependencies. Re-runs the frozen procedures into a scratch folder and compares the new records with the committed ones, field by field. Appends to `docs/reproducibility/RERUN.md`.

```bash
cd machine-learning/reporting
pip install -r requirements-dev.txt
pytest -q
PYTHONPATH=src python -m thesis_report.audit
PYTHONPATH=src python -m thesis_report.rerun --data-root ../../data/raw --work /tmp/rerun
```

Full instructions: `docs/reproducibility/REPRODUCE.md`.
