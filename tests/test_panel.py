from datetime import datetime, timedelta, timezone

import polars as pl

from odds.panel import build_panel, combine_shards, horizon_prices, load_markets


def ts(s: str) -> datetime:
    return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)


DATA_END = ts("2025-12-31T00:00:00")


def markets_df(**extra_cols) -> pl.DataFrame:
    rows = {
        "ticker": ["A", "B", "C", "D", "E", "F", "A"],
        "event_ticker": ["EVA-1", "EVB-1", "KXMVEPARLAY-1", "EVD-1", "EVE-1", "EVF-1", "EVA-1"],
        "market_type": ["binary", "binary", "binary", "scalar", "binary", "binary", "binary"],
        "title": list("ABCDEFA"),
        "result": ["yes", "no", "yes", "yes", "", "no", "yes"],
        "open_time": [ts("2025-05-01T00:00:00")] * 7,
        "close_time": [ts("2025-06-10T12:00:00")] * 5 + [ts("2025-12-25T00:00:00"), ts("2025-06-10T12:00:00")],
    }
    rows.update(extra_cols)
    return pl.DataFrame(rows)


def trades_df(a_mid_price: int = 55) -> pl.DataFrame:
    return pl.DataFrame({
        "trade_id": ["t1", "t2", "t3", "t4", "t5", "t6"],
        "ticker": ["A", "A", "A", "A", "B", "A"],
        "count": [10, 5, 7, 3, 4, 1],
        "yes_price": [30, 40, a_mid_price, 80, 20, 99],
        "created_time": [ts("2025-06-01T00:00:00"), ts("2025-06-03T11:00:00"), ts("2025-06-03T13:00:00"),
                         ts("2025-06-09T10:00:00"), ts("2025-05-30T00:00:00"), ts("2025-06-11T00:00:00")],
    })


def panel_for(trades: pl.DataFrame, markets: pl.DataFrame | None = None) -> pl.DataFrame:
    m, _ = load_markets(markets if markets is not None else markets_df(), DATA_END)
    prices = combine_shards([horizon_prices(trades.lazy(), m)])
    panel, _ = build_panel(m, prices)
    return panel


def test_load_markets_filters_and_counts():
    m, c = load_markets(markets_df(), DATA_END)
    assert sorted(m["ticker"].to_list()) == ["A", "B"]
    assert c["duplicate_tickers"] == 1 and c["non_binary"] == 1 and c["parlay"] == 1
    assert c["unresolved_or_void"] == 1 and c["near_data_end"] == 1 and c["eligible"] == 2
    assert m.filter(pl.col("ticker") == "A")["y"].item() == 1
    assert m.filter(pl.col("ticker") == "A")["series"].item() == "EVA"


def test_point_in_time_prices():
    p = panel_for(trades_df())
    a7 = p.filter((pl.col("ticker") == "A") & (pl.col("horizon") == "7d"))
    a1 = p.filter((pl.col("ticker") == "A") & (pl.col("horizon") == "1d"))
    assert a7["p"].item() == 0.40          # t3 at 13:00 is after the 12:00 cutoff
    assert a7["cum_contracts"].item() == 15
    assert a1["p"].item() == 0.80
    assert p.filter((pl.col("ticker") == "A") & (pl.col("horizon") == "30d")).height == 0  # no trade by then
    assert p.filter(pl.col("ticker") == "B").height == 0  # only trade is >48h stale at every horizon


def test_later_trades_do_not_change_horizon_price():
    base = panel_for(trades_df(55)).sort(["ticker", "horizon"])
    moved = panel_for(trades_df(1)).sort(["ticker", "horizon"])
    assert base.filter(pl.col("horizon") == "7d")["p"].to_list() == moved.filter(pl.col("horizon") == "7d")["p"].to_list()


def test_end_of_life_market_columns_are_ignored():
    a = panel_for(trades_df(), markets_df(last_price=[1] * 7, yes_bid=[1] * 7))
    b = panel_for(trades_df(), markets_df(last_price=[99] * 7, yes_bid=[99] * 7))
    assert a.equals(b)


def test_shards_combine_like_one_file():
    t = trades_df()
    m, _ = load_markets(markets_df(), DATA_END)
    one = combine_shards([horizon_prices(t.lazy(), m)]).sort(["ticker", "horizon"])
    two = combine_shards([horizon_prices(t[:3].lazy(), m), horizon_prices(t[3:].lazy(), m)]).sort(["ticker", "horizon"])
    assert one.equals(two)


def test_same_timestamp_tie_breaks_on_trade_id():
    t = pl.DataFrame({"trade_id": ["z9", "a1"], "ticker": ["A", "A"], "count": [1, 1], "yes_price": [70, 20],
                      "created_time": [ts("2025-06-09T10:00:00")] * 2})
    p = panel_for(t)
    assert p.filter(pl.col("horizon") == "1d")["p"].item() == 0.70  # "z9" sorts last


def test_cutoff_freshness_and_open_boundaries():
    m, _ = load_markets(markets_df(), DATA_END)
    t = pl.DataFrame({'trade_id': ['a','b','c'], 'ticker': ['A']*3, 'count': [1]*3,
        'yes_price': [10,20,99], 'created_time': [ts('2025-06-01T12:00:00'), ts('2025-06-03T12:00:00'), ts('2025-06-03T12:00:01')]})
    p = panel_for(t)
    a = p.filter(pl.col('horizon') == '7d')
    assert a['p'].item() == .20 and a['cum_contracts'].item() == 2
    only_old = panel_for(t.head(1))
    assert only_old.filter(pl.col('horizon') == '7d')['p'].item() == .10
    later = t.head(1).with_columns(pl.lit(ts('2025-06-01T11:59:59')).alias('created_time'))
    assert panel_for(later).filter(pl.col('horizon') == '7d').height == 0
