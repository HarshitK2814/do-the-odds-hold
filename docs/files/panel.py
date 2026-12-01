"""Point-in-time horizon prices for resolved Kalshi binary markets.

Price at horizon h = YES price (dollars) of the last trade with created_time <= close_time - h, kept only if
that trade is within STALE of the horizon moment. Only trades are used: the market file's bid/ask/last_price/
volume columns are end-of-life snapshots (look-ahead) and are never read.
"""
from __future__ import annotations

from datetime import datetime, timedelta

import polars as pl

HORIZONS: dict[str, timedelta] = {"1d": timedelta(days=1), "7d": timedelta(days=7), "30d": timedelta(days=30)}
STALE = timedelta(hours=48)
SETTLE_GAP = timedelta(days=14)
MARKET_COLS = ["ticker", "event_ticker", "market_type", "title", "result", "open_time", "close_time"]
TRADE_COLS = ["trade_id", "ticker", "count", "yes_price", "created_time"]
PARLAY_PREFIX = "KXMVE"
_ORDER = ["created_time", "trade_id"]


def load_markets(markets: pl.DataFrame, data_end: datetime) -> tuple[pl.DataFrame, dict]:
    counts: dict = {"raw_rows": markets.height}
    m = markets.select(MARKET_COLS).unique(subset="ticker", keep="first", maintain_order=True)
    counts["duplicate_tickers"] = counts["raw_rows"] - m.height
    m = m.with_columns(series=pl.col("event_ticker").str.split("-").list.first())
    unresolved = ~pl.col("result").is_in(["yes", "no"])
    counts["unresolved_or_void_by_result"] = {
        str(k): int(v) for k, v in m.filter(unresolved.fill_null(True)).group_by("result").len().iter_rows()
    }
    steps = [
        ("non_binary", pl.col("market_type") != "binary"),
        ("parlay", pl.col("series").str.starts_with(PARLAY_PREFIX)),
        ("unresolved_or_void", unresolved),
        ("near_data_end", pl.col("close_time") > data_end - SETTLE_GAP),
    ]
    for name, drop in steps:
        drop = drop.fill_null(True)
        counts[name] = m.filter(drop).height
        m = m.filter(~drop)
    counts["eligible"] = m.height
    m = m.select("ticker", "event_ticker", "series", "title", "open_time", "close_time",
                 y=(pl.col("result") == "yes").cast(pl.Int8))
    return m, counts


def horizon_prices(trades: pl.LazyFrame, markets: pl.DataFrame) -> pl.DataFrame:
    """Per (ticker, horizon) on one trades shard: last trade at or before close_time - h, contracts traded up to
    then, and trades in the STALE window before then. Combine shards with combine_shards."""
    base = trades.select(TRADE_COLS).join(markets.lazy().select("ticker", "close_time"), on="ticker", how="inner")
    parts = []
    for name, h in HORIZONS.items():
        parts.append(
            base.with_columns(t_h=pl.col("close_time") - h)
            .filter(pl.col("created_time") <= pl.col("t_h"))
            .group_by("ticker")
            .agg(
                last_time=pl.col("created_time").max(),
                last_trade_id=pl.col("trade_id").sort_by(_ORDER).last(),
                price=pl.col("yes_price").sort_by(_ORDER).last(),
                cum_contracts=pl.col("count").sum().cast(pl.Int64),
                n_trades_window=(pl.col("created_time") > pl.col("t_h") - STALE).sum().cast(pl.Int64),
            )
            .with_columns(horizon=pl.lit(name))
        )
    return pl.concat(parts).collect()


def combine_shards(parts: list[pl.DataFrame]) -> pl.DataFrame:
    df = pl.concat(parts).sort(["ticker", "horizon", "last_time", "last_trade_id"])
    return df.group_by(["ticker", "horizon"], maintain_order=True).agg(
        last_time=pl.col("last_time").last(),
        last_trade_id=pl.col("last_trade_id").last(),
        price=pl.col("price").last(),
        cum_contracts=pl.col("cum_contracts").sum(),
        n_trades_window=pl.col("n_trades_window").sum(),
    )


def build_panel(markets: pl.DataFrame, prices: pl.DataFrame) -> tuple[pl.DataFrame, dict]:
    hz = pl.DataFrame({"horizon": list(HORIZONS), "h_s": [int(h.total_seconds()) for h in HORIZONS.values()]})
    df = (prices.join(markets, on="ticker", how="inner").join(hz, on="horizon", how="inner")
          .with_columns(t_h=pl.col("close_time") - pl.duration(seconds=pl.col("h_s"))))
    stale = pl.col("last_time") < pl.col("t_h") - STALE
    not_open = pl.col("open_time") > pl.col("t_h")
    counts = {}
    for name in HORIZONS:
        d = df.filter(pl.col("horizon") == name)
        counts[name] = {"priced": d.height, "stale": d.filter(stale).height,
                        "not_open": d.filter(~stale & not_open).height}
    df = df.filter(~stale & ~not_open)
    for name in HORIZONS:
        counts[name]["kept"] = df.filter(pl.col("horizon") == name).height
    panel = df.select("ticker", "event_ticker", "series", "title", "horizon", "open_time", "close_time", "t_h",
                      "last_time", (pl.col("price") / 100.0).alias("p"), "y", "cum_contracts", "n_trades_window")
    return panel.sort(["horizon", "close_time", "ticker"]), counts
