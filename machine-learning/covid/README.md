# covid_ml — WHO weekly COVID-19 analytics and forecasting feasibility (WP9 W2/W3)

Research prototype. It forecasts a **reporting series**, not infections. It is not an
epidemiological model or a public-health tool.

## What it does

- Loads the WHO weekly cases/deaths file. The file must match the registered SHA-256
  (`docs/claude/DATASET_REGISTRY.md`, `who_covid_weekly`).
- Builds one weekly series per country with quality checks:
  - weeks before a country's first report → 0;
  - a missing or negative week inside the window is refused, never filled;
  - deaths are described only, and their missing weeks are counted.
- Descriptive summary per country: totals, peak week, zero weeks, totals by year.
- Rolling-origin forecasting of `log(1 + weekly cases)`:
  - step 1 week, at least 52 training weeks, horizons 1–4;
  - models: `naive`, `drift`, `snaive`, `ses`, `holt_damped`, `lag_ridge`.
  - Settings are fixed in `forecast.py`. Smoothing parameters are chosen only on each origin's training data.
- Metrics: MAE (log scale), MASE and MAE in cases. Each model is compared with `naive`
  using a 95% moving-block bootstrap interval (block 8, 2000 resamples, seed 20261203).
- The analysis plan (countries and windows) is pre-declared in `src/covid_ml/run.py`.

## Run

```bash
cd machine-learning/covid
pip install -r requirements-dev.txt
pytest -q                               # synthetic data only
PYTHONPATH=src python -m covid_ml.run   # needs data/raw/who_covid/… (see registry)
```

Results go to `results/who_weekly/`:
- `who_weekly_report.json`, which records the code commit, a dirty flag, the data checksum and the environment;
- `who_weekly_report.md`;
- `forecasts.csv.gz`, with every forecast.

Run it from a clean commit so the record is reproducible.

## App export (W7, decision #38)

```bash
PYTHONPATH=src python -m covid_ml.export_app   # writes frontend/src/results/analytics.json
```

The exporter reads only committed records (this package's W2/W3 results and the diabetes
W1 descriptive records, with small-cell suppression already applied). It never recomputes
anything and exports no rows. Weekly counts come from the stored log(1 + cases) values,
so they are rounded to 3 significant figures and labelled approximate; totals and peaks are
exact. `tests/test_export_app.py` fails if the committed JSON drifts from the records.

## Limits

- WHO revises past weeks, so results hold for the pinned file only.
- Reported counts depend on testing and reporting policy. Many countries reported less
  often from August 2023, which is why the primary window ends there.
- Four countries, one data source and short series give wide intervals. These are
  feasibility results, not general claims.

Data citation: World Health Organization 2023 data.who.int, WHO Coronavirus (COVID-19)
dashboard > More resources [Dashboard]. https://data.who.int/dashboards/covid19/more-resources
