"""python -m odds.cli quick  -> synthetic end-to-end check (no data needed)
python -m odds.cli full   -> verify snapshot, build panel, H1/H2, PDF (needs data/raw and PREREG_HASH)"""
from __future__ import annotations

import runpy
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import polars as pl

ROOT = Path(__file__).resolve().parents[2]


def quick() -> None:
    from odds import calib
    from odds.panel import build_panel, combine_shards, horizon_prices, load_markets

    t0 = datetime(2025, 6, 10, 12, tzinfo=timezone.utc)
    markets = pl.DataFrame({"ticker": ["A"], "event_ticker": ["EV-1"], "market_type": ["binary"], "title": ["A"],
                            "result": ["yes"], "open_time": [t0 - timedelta(days=40)], "close_time": [t0]})
    trades = pl.DataFrame({"trade_id": ["1", "2"], "ticker": ["A", "A"], "count": [1, 1], "yes_price": [40, 90],
                           "created_time": [t0 - timedelta(days=8), t0 - timedelta(days=6)]})
    m, _ = load_markets(markets, t0 + timedelta(days=60))
    panel, _ = build_panel(m, combine_shards([horizon_prices(trades.lazy(), m)]))
    assert panel.filter(pl.col("horizon") == "7d")["p"].item() == 0.40
    rng = np.random.default_rng(0)
    p = rng.integers(1, 100, 20_000) / 100
    y = (rng.random(20_000) < p).astype(float)
    d = calib.bootstrap_calibration(p, y, np.arange(20_000) // 4, n_boot=200, seed=0)
    lo, hi = np.quantile(d["slope"], [0.025, 0.975])
    assert lo < 1.0 < hi
    print("QUICK OK")


def full() -> None:
    from odds.confirm import run_milestone_a
    from odds.report import build

    runpy.run_path(str(ROOT / "scripts" / "build_panel.py"), run_name="__main__")
    run_milestone_a(ROOT)
    print(build(ROOT, "Code, data manifest and pre-registration: github.com/HarshitK2814/do-the-odds-hold"))


if __name__ == "__main__":
    {"quick": quick, "full": full}[sys.argv[1] if len(sys.argv) > 1 else "quick"]()
