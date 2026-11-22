"""Milestone A: H1 (calibration slope) and H2 (longshot gap) on the locked test, plus labelled exploratory slices."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl
import yaml
from qcore.bootstrap import percentile_ci
from qcore.splits import Splits, file_hash, select

from odds import calib

SEED_H1, SEED_H2, SEED_EXPL = 20261122, 20261123, 11
CUTOFF, PRIMARY = 0.15, "7d"
MIN_FIT_MARKETS, MIN_FIT_EVENTS, MIN_LONGSHOT = 200, 30, 50


def load_period(panel: pl.DataFrame, splits: Splits, period: str, prereg_path, horizon: str = PRIMARY) -> pd.DataFrame:
    df = panel.filter(pl.col("horizon") == horizon).to_pandas()
    df.index = pd.DatetimeIndex(df["close_time"]).tz_convert(None)
    return select(df.sort_index(), splits, period, prereg_path)


def verdict(p: float) -> str:
    if p < 0.01:
        return "supported"
    if p < 0.05:
        return "pending final Holm"
    return "not supported"


def _arrays(df: pd.DataFrame):
    return df["p"].to_numpy(float), df["y"].to_numpy(float), df["event_ticker"].to_numpy()


def h1(df: pd.DataFrame, n_boot: int = 5000) -> dict:
    p, y, c = _arrays(df)
    a, b = calib.calibration_fit(p, y)
    d = calib.bootstrap_calibration(p, y, c, n_boot, SEED_H1)
    s, i = np.asarray(d["slope"]), np.asarray(d["intercept"])
    ok = np.isfinite(s) & np.isfinite(i)
    pv = calib.two_sided_p(d["slope"], 1.0)
    return {"n_markets": int(len(df)), "n_events": int(pd.unique(c).size), "intercept": a, "slope": b,
            "slope_ci95": list(percentile_ci(s[ok])), "intercept_ci95": list(percentile_ci(i[ok])),
            "p": pv, "verdict": verdict(pv), "n_boot": n_boot, "seed": SEED_H1,
            "n_failed_draws": int((~ok).sum())}


def h2(df: pd.DataFrame, n_boot: int = 5000) -> dict:
    p, y, c = _arrays(df[df["p"] < CUTOFF])
    d = np.asarray(calib.bootstrap_longshot(p, y, c, CUTOFF, n_boot, SEED_H2))
    fin = d[np.isfinite(d)]
    pv = calib.one_sided_p_ge(d, 0.0)
    return {"n_markets": int(len(p)), "n_events": int(pd.unique(c).size), "mean_price": float(p.mean()),
            "freq": float(y.mean()), "gap": calib.longshot_gap(p, y, cutoff=CUTOFF),
            "gap_ci95": list(percentile_ci(fin)), "gap_upper95_one_sided": float(np.quantile(fin, 0.95)),
            "p": pv, "verdict": verdict(pv), "n_boot": n_boot, "seed": SEED_H2,
            "n_failed_draws": int((~np.isfinite(d)).sum())}


def describe(df: pd.DataFrame, n_boot: int, seed: int) -> dict:
    p, y, c = _arrays(df)
    n_ev = int(pd.unique(c).size)
    out = {"n_markets": int(len(df)), "n_events": n_ev, **{k: v for k, v in calib.murphy(p, y).items() if k != "n"},
           "slope": np.nan, "slope_lo": np.nan, "slope_hi": np.nan,
           "gap": np.nan, "gap_lo": np.nan, "gap_hi": np.nan, "n_longshot": int((p < CUTOFF).sum())}
    if len(df) >= MIN_FIT_MARKETS and n_ev >= MIN_FIT_EVENTS and np.unique(p).size >= 2:
        out["slope"] = calib.calibration_fit(p, y)[1]
        s = np.asarray(calib.bootstrap_calibration(p, y, c, n_boot, seed)["slope"])
        out["slope_lo"], out["slope_hi"] = percentile_ci(s[np.isfinite(s)])
    if out["n_longshot"] >= MIN_LONGSHOT:
        out["gap"] = calib.longshot_gap(p, y, cutoff=CUTOFF)
        g = np.asarray(calib.bootstrap_longshot(p, y, c, CUTOFF, n_boot, seed))
        out["gap_lo"], out["gap_hi"] = percentile_ci(g[np.isfinite(g)])
    return out


def run_milestone_a(root: Path, n_boot: int = 5000, n_boot_expl: int = 1000) -> dict:
    root = Path(root)
    prereg = root / "research" / "preregistration.md"
    sp = Splits.from_dict(yaml.safe_load((root / "configs" / "splits.yaml").read_text()))
    panel = pl.read_parquet(root / "data" / "panel.parquet")
    test = load_period(panel, sp, "test", prereg)

    headline = {"prereg_hash": file_hash(prereg), "splits": yaml.safe_load((root / "configs" / "splits.yaml").read_text()),
                "h1": h1(test, n_boot), "h2": h2(test, n_boot),
                "test_7d_murphy": calib.murphy(test["p"].to_numpy(float), test["y"].to_numpy(float)),
                "holm_safe_threshold": 0.01, "holm_family_size": 5}

    rows = []

    def add(period, horizon, kind, name, df):
        rows.append({"period": period, "horizon": horizon, "slice_type": kind, "slice": name,
                     "label": "exploratory", **describe(df, n_boot_expl, SEED_EXPL)})

    dev = load_period(panel, sp, "development", prereg)
    for period in ["development", "validation", "test"]:
        add(period, PRIMARY, "all", "all", load_period(panel, sp, period, prereg))
    for h in ["1d", "30d"]:
        add("test", h, "all", "all", load_period(panel, sp, "test", prereg, horizon=h))
    for cat, g in test.groupby("category"):
        add("test", PRIMARY, "category", cat, g)
    cuts = np.quantile(dev["cum_contracts"], [1 / 3, 2 / 3])
    tercile = np.digitize(test["cum_contracts"], cuts)
    for t, name in enumerate(["low", "mid", "high"]):
        add("test", PRIMARY, "liquidity", name, test[tercile == t])
    headline["liquidity_cuts_contracts"] = [float(x) for x in cuts]

    out = root / "results" / "milestone_a"
    out.mkdir(parents=True, exist_ok=True)
    (out / "headline.json").write_text(json.dumps(headline, indent=2, default=float) + "\n")
    pd.DataFrame(rows).to_csv(out / "exploratory.csv", index=False)
    return headline
