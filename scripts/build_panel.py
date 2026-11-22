"""Build data/panel.parquet from the frozen snapshot; write results/panel_counts.json (counts only, no outcomes)."""
import json
from pathlib import Path

import polars as pl

from odds.categories import add_category, load_rules
from odds.data import verify_snapshot
from odds.panel import MARKET_COLS, build_panel, combine_shards, horizon_prices, load_markets

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"


def main() -> None:
    verify_snapshot(ROOT / "snapshot" / "MANIFEST.json", RAW)
    trade_files = sorted(RAW.glob("trades-*.parquet"))
    market_files = sorted(RAW.glob("markets-*.parquet"))
    data_start, data_end = pl.scan_parquet(trade_files).select(
        pl.col("created_time").min().alias("lo"), pl.col("created_time").max().alias("hi")).collect().row(0)
    n_trades = pl.scan_parquet(trade_files).select(pl.len()).collect().item()
    markets = pl.concat([pl.read_parquet(f, columns=MARKET_COLS) for f in market_files])
    m, counts = load_markets(markets, data_end)
    del markets
    parts = []
    for f in trade_files:
        parts.append(horizon_prices(pl.scan_parquet(f), m))
        print(f.name, parts[-1].height, flush=True)
    panel, hcounts = build_panel(m, combine_shards(parts))
    panel = add_category(panel, load_rules(ROOT / "configs" / "categories.yaml"))
    panel.write_parquet(ROOT / "data" / "panel.parquet", compression="zstd")
    (ROOT / "results").mkdir(exist_ok=True)
    out = {"data_start": str(data_start), "data_end": str(data_end), "n_trades": n_trades, "markets": counts, "horizons": hcounts,
           "events_7d": panel.filter(pl.col("horizon") == "7d")["event_ticker"].n_unique()}
    (ROOT / "results" / "panel_counts.json").write_text(json.dumps(out, indent=2, default=str) + "\n")
    print(json.dumps(out, indent=2, default=str))


if __name__ == "__main__":
    main()
