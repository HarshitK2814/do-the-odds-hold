"""Calibration statistics with event-clustered bootstrap. p in (0, 1) are prices, y in {0, 1} outcomes.

Calibration fit: logistic regression of y on [1, logit(p)]. Slope 1 and intercept 0 = calibrated.
Slope > 1: outcomes are more extreme than prices (cheap contracts too expensive, dear ones too cheap:
the longshot pattern). Slope < 1: prices are more extreme than outcomes (overconfident).
"""
from __future__ import annotations

from typing import Iterator

import numpy as np
import pandas as pd

EPS = 1e-6
EDGES10 = np.linspace(0.0, 1.0, 11)


def logit(p) -> np.ndarray:
    p = np.clip(np.asarray(p, float), EPS, 1 - EPS)
    return np.log(p / (1 - p))


def fit_logistic(x, y, w=None, iters: int = 100, tol: float = 1e-12) -> tuple[float, float]:
    """Weighted logistic regression of y (0..1; may be a group mean) on [1, x], Newton's method from (0, 1).

    Returns (nan, nan) if the solve is singular, any value becomes non-finite, or it does not converge.
    """
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    w = np.ones_like(x) if w is None else np.asarray(w, float)
    X = np.column_stack([np.ones_like(x), x])
    beta = np.array([0.0, 1.0])
    with np.errstate(over="ignore"):
        for _ in range(iters):
            mu = 1.0 / (1.0 + np.exp(-(X @ beta)))
            grad = X.T @ (w * (y - mu))
            hess = (X * (w * mu * (1 - mu))[:, None]).T @ X
            try:
                step = np.linalg.solve(hess, grad)
            except np.linalg.LinAlgError:
                return float("nan"), float("nan")
            beta = beta + step
            if not (np.all(np.isfinite(step)) and np.all(np.isfinite(beta))):
                return float("nan"), float("nan")
            if np.max(np.abs(step)) < tol:
                return float(beta[0]), float(beta[1])
    return float("nan"), float("nan")


class _Grouped:
    """Prices are whole cents, so the fit runs on <= 99 groups: fast enough for 5000 bootstrap refits."""

    def __init__(self, p, y):
        self.levels, self.inv = np.unique(np.asarray(p, float), return_inverse=True)
        self.x = logit(self.levels)
        self.y = np.asarray(y, float)

    def fit(self, w=None) -> tuple[float, float]:
        k = len(self.levels)
        n = np.bincount(self.inv, weights=w, minlength=k)
        s = np.bincount(self.inv, weights=self.y if w is None else w * self.y, minlength=k)
        keep = n > 0
        if np.count_nonzero(keep) < 2:
            return float("nan"), float("nan")
        return fit_logistic(self.x[keep], s[keep] / n[keep], n[keep])


def calibration_fit(p, y, w=None) -> tuple[float, float]:
    return _Grouped(p, y).fit(w)


def cluster_weight_draws(clusters, n_boot: int, seed: int) -> Iterator[np.ndarray]:
    """Row weights for resampling whole clusters with replacement (multinomial cluster counts)."""
    codes = np.unique(np.asarray(clusters), return_inverse=True)[1].ravel()
    g = int(codes.max()) + 1
    rng = np.random.default_rng(seed)
    probs = np.full(g, 1.0 / g)
    for _ in range(n_boot):
        yield rng.multinomial(g, probs)[codes].astype(float)


def bootstrap_calibration(p, y, clusters, n_boot: int = 5000, seed: int = 0) -> dict[str, np.ndarray]:
    grouped = _Grouped(p, y)
    a, b = np.empty(n_boot), np.empty(n_boot)
    for i, w in enumerate(cluster_weight_draws(clusters, n_boot, seed)):
        a[i], b[i] = grouped.fit(w)
    return {"intercept": a, "slope": b}


def longshot_gap(p, y, w=None, cutoff: float = 0.15) -> float:
    p = np.asarray(p, float)
    y = np.asarray(y, float)
    w = np.ones_like(p) if w is None else np.asarray(w, float)
    m = p < cutoff
    return float(np.sum(w[m] * (y[m] - p[m])) / np.sum(w[m]))


def bootstrap_longshot(p, y, clusters, cutoff: float = 0.15, n_boot: int = 5000, seed: int = 0) -> np.ndarray:
    p = np.asarray(p, float)
    m = p < cutoff
    d = np.asarray(y, float)[m] - p[m]
    out = np.empty(n_boot)
    for i, w in enumerate(cluster_weight_draws(np.asarray(clusters)[m], n_boot, seed)):
        out[i] = np.sum(w * d) / np.sum(w)
    return out


def _bin(p, edges) -> np.ndarray:
    return np.clip(np.searchsorted(edges, np.asarray(p, float), side="right") - 1, 0, len(edges) - 2)


def brier(p, y) -> float:
    return float(np.mean((np.asarray(p, float) - np.asarray(y, float)) ** 2))


def murphy(p, y, edges=EDGES10) -> dict:
    p = np.asarray(p, float)
    y = np.asarray(y, float)
    b = _bin(p, edges)
    k = len(edges) - 1
    n_k = np.bincount(b, minlength=k).astype(float)
    sp = np.bincount(b, weights=p, minlength=k)
    sy = np.bincount(b, weights=y, minlength=k)
    ok = n_k > 0
    pk, ok_freq = sp[ok] / n_k[ok], sy[ok] / n_k[ok]
    ybar, n = y.mean(), len(y)
    return {"brier": brier(p, y), "reliability": float(np.sum(n_k[ok] * (pk - ok_freq) ** 2) / n),
            "resolution": float(np.sum(n_k[ok] * (ok_freq - ybar) ** 2) / n),
            "uncertainty": float(ybar * (1 - ybar)), "n": int(n)}


def reliability_table(p, y, edges) -> pd.DataFrame:
    df = pd.DataFrame({"b": _bin(p, edges), "p": np.asarray(p, float), "y": np.asarray(y, float)})
    g = df.groupby("b").agg(n=("y", "size"), mean_price=("p", "mean"), freq=("y", "mean"))
    g = g.reindex(range(len(edges) - 1))
    g["n"] = g["n"].fillna(0).astype(int)
    g.insert(0, "bin_hi", edges[1:])
    g.insert(0, "bin_lo", edges[:-1])
    return g.reset_index(drop=True)


def bootstrap_bin_freq(p, y, clusters, edges, n_boot: int = 1000, seed: int = 0) -> np.ndarray:
    b = _bin(p, edges)
    y = np.asarray(y, float)
    k = len(edges) - 1
    out = np.full((n_boot, k), np.nan)
    for i, w in enumerate(cluster_weight_draws(clusters, n_boot, seed)):
        n = np.bincount(b, weights=w, minlength=k)
        s = np.bincount(b, weights=w * y, minlength=k)
        out[i, n > 0] = s[n > 0] / n[n > 0]
    return out


def _finite(draws) -> np.ndarray:
    d = np.asarray(draws, float).ravel()
    return d[np.isfinite(d)]


def two_sided_p(draws, null: float) -> float:
    d = _finite(draws)
    m = len(d)
    if m == 0:
        return float("nan")
    lo = (1 + np.sum(d <= null)) / (m + 1)
    hi = (1 + np.sum(d >= null)) / (m + 1)
    return float(min(1.0, 2 * min(lo, hi)))


def one_sided_p_ge(draws, null: float) -> float:
    """p-value for H0: statistic >= null (alternative: statistic < null)."""
    d = _finite(draws)
    m = len(d)
    if m == 0:
        return float("nan")
    return float((1 + np.sum(d >= null)) / (m + 1))


def holm(pvals: dict[str, float]) -> dict[str, float]:
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m = len(items)
    out, running = {}, 0.0
    for i, (k, p) in enumerate(items):
        running = max(running, min(1.0, (m - i) * p))
        out[k] = running
    return out
