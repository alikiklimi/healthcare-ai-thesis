"""Forecasting models and rolling-origin evaluation (decisions #33, #34, #37).

All models work on y = log(1 + weekly reported cases) and see ONLY the
observations up to the forecast origin. Their settings are fixed here, before
any evaluation (no tuning on evaluation errors):

* ``naive``        last value
* ``drift``        last value + h x average change over the training history
* ``snaive``       value 52 weeks earlier (seasonal naive)
* ``ses``          simple exponential smoothing; alpha chosen on the training
                   history by one-step squared error (grid 0.05..1.00)
* ``holt_damped``  damped-trend exponential smoothing; alpha, beta, phi chosen
                   the same way from fixed grids
* ``lag_ridge``    direct multi-horizon ridge regression (alpha 1.0) on the last
                   3 weekly changes, one model per horizon

Evaluation: rolling origin, step 1 week, horizons 1-4, minimum 52 training weeks,
the same origins for every model. Metrics: MAE on the log scale, MASE (absolute
error / mean absolute one-step change in that origin's training data), MAE on
counts. Differences from ``naive`` get a 95% moving-block bootstrap interval
(block 8 weeks, 2000 resamples, seed 20261203), because errors at neighbouring
origins are correlated.
"""
from __future__ import annotations

import numpy as np
from sklearn.linear_model import Ridge

HORIZONS = (1, 2, 3, 4)
MIN_TRAIN = 52
SEASON = 52
N_LAGS = 3
RIDGE_ALPHA = 1.0
BLOCK = 8
N_BOOT = 2000
BOOT_SEED = 20261203
ALPHAS = np.round(np.linspace(0.05, 1.0, 20), 2)
HOLT_ALPHAS = np.round(np.linspace(0.1, 1.0, 10), 2)
HOLT_BETAS = np.array([0.01, 0.05, 0.1, 0.2, 0.3])
HOLT_PHIS = np.array([0.8, 0.9, 0.95, 0.98])


def naive(y, H):
    return np.full(H, y[-1])


def drift(y, H):
    slope = (y[-1] - y[0]) / (len(y) - 1)
    return y[-1] + slope * np.arange(1, H + 1)


def snaive(y, H, m=SEASON):
    if len(y) < m:
        raise ValueError("seasonal naive needs at least one season of history")
    return np.array([y[len(y) - m + (h - 1) % m] for h in range(1, H + 1)])


def ses(y, H):
    """Simple exponential smoothing, alpha by one-step SSE (vectorised over the grid)."""
    level = np.full(ALPHAS.shape, y[0])
    sse = np.zeros(ALPHAS.shape)
    for t in range(1, len(y)):
        err = y[t] - level
        sse += err ** 2
        level = level + ALPHAS * err
    return np.full(H, level[np.argmin(sse)])


def holt_damped(y, H):
    """Damped additive trend, (alpha, beta, phi) by one-step SSE over a fixed grid."""
    a, b, p = (g.ravel() for g in np.meshgrid(HOLT_ALPHAS, HOLT_BETAS, HOLT_PHIS, indexing="ij"))
    level = np.full(a.shape, y[0])
    trend = np.full(a.shape, y[1] - y[0])
    sse = np.zeros(a.shape)
    for t in range(1, len(y)):
        pred = level + p * trend
        err = y[t] - pred
        sse += err ** 2
        new_level = pred + a * err
        trend = p * trend + a * b * err
        level = new_level
    k = int(np.argmin(sse))
    damp = np.cumsum(p[k] ** np.arange(1, H + 1))
    return level[k] + damp * trend[k]


def lag_ridge(y, H):
    """Direct ridge forecast of y[t+h] - y[t] from the last N_LAGS weekly changes."""
    d = np.diff(y)
    out = np.empty(H)
    last = d[-N_LAGS:][::-1]
    for h in range(1, H + 1):
        X, target = [], []
        for t in range(N_LAGS, len(y) - h):  # t = origin index inside the training data
            X.append(d[t - N_LAGS:t][::-1])
            target.append(y[t + h] - y[t])
        model = Ridge(alpha=RIDGE_ALPHA).fit(np.array(X), np.array(target))
        out[h - 1] = y[-1] + model.predict(last.reshape(1, -1))[0]
    return out


MODELS = {"naive": naive, "drift": drift, "snaive": snaive, "ses": ses,
          "holt_damped": holt_damped, "lag_ridge": lag_ridge}


def rolling_origin(y, models=MODELS, horizons=HORIZONS, min_train=MIN_TRAIN) -> list[dict]:
    """One row per (origin, horizon, model). ``y`` is on the log scale."""
    y = np.asarray(y, dtype=float)
    H = max(horizons)
    rows = []
    for origin in range(min_train - 1, len(y) - 1):
        train = y[:origin + 1]  # nothing after the origin is visible
        scale = float(np.mean(np.abs(np.diff(train))))
        preds = {name: f(train, H) for name, f in models.items()}
        for h in horizons:
            if origin + h >= len(y):
                continue
            actual = y[origin + h]
            for name, p in preds.items():
                err = abs(p[h - 1] - actual)
                rows.append({"origin": origin, "h": h, "model": name, "forecast": float(p[h - 1]),
                             "actual": float(actual), "abs_err": float(err),
                             "scaled_err": float(err / scale) if scale > 0 else None,
                             "abs_err_count": float(abs(np.expm1(p[h - 1]) - np.expm1(actual)))})
    return rows


def block_bootstrap_mean_ci(x, block=BLOCK, n_boot=N_BOOT, seed=BOOT_SEED, alpha=0.05) -> tuple[float, float]:
    """Percentile CI for the mean of a serially correlated series (moving blocks)."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n < 2 * block:
        return float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    starts = np.arange(n - block + 1)
    k = int(np.ceil(n / block))
    means = np.empty(n_boot)
    for i in range(n_boot):
        idx = (rng.choice(starts, k)[:, None] + np.arange(block)).ravel()[:n]
        means[i] = x[idx].mean()
    lo, hi = np.quantile(means, [alpha / 2, 1 - alpha / 2])
    return float(lo), float(hi)


def summarise(rows: list[dict], baseline: str = "naive") -> list[dict]:
    """Per model and horizon: n, MAE (log), MASE, MAE (counts), difference vs baseline with CI."""
    out = []
    models = sorted({r["model"] for r in rows}, key=list(MODELS).index)
    for h in sorted({r["h"] for r in rows}):
        base = {r["origin"]: r["abs_err"] for r in rows if r["h"] == h and r["model"] == baseline}
        for m in models:
            sub = [r for r in rows if r["h"] == h and r["model"] == m]
            sub.sort(key=lambda r: r["origin"])
            scaled = [r["scaled_err"] for r in sub if r["scaled_err"] is not None]
            diff = np.array([r["abs_err"] - base[r["origin"]] for r in sub])
            lo, hi = block_bootstrap_mean_ci(diff) if m != baseline else (None, None)
            out.append({"h": h, "model": m, "n_origins": len(sub),
                        "mae_log": float(np.mean([r["abs_err"] for r in sub])),
                        "mase": float(np.mean(scaled)) if scaled else None,
                        "mae_count": float(np.mean([r["abs_err_count"] for r in sub])),
                        "diff_mae_log_vs_naive": None if m == baseline else float(diff.mean()),
                        "diff_lo": lo, "diff_hi": hi,
                        "share_better_than_naive": None if m == baseline else float(np.mean(diff < 0))})
    return out
