# scripts/make_splits.py
"""Split dates by resolution (close) date of 7d-horizon markets: oldest 60% development, next 20% validation,
latest 20% locked test. Reads only the close_time column."""
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import polars as pl

ROOT = Path(__file__).resolve().parents[1]
FREEZE = date(2026, 11, 22)

ct = (pl.read_parquet(ROOT / "data" / "panel.parquet", columns=["horizon", "close_time"])
      .filter(pl.col("horizon") == "7d")["close_time"].to_pandas())
s = pd.Series(pd.DatetimeIndex(ct).tz_convert(None)).sort_values()
first, last = s.iloc[0].date(), s.iloc[-1].date()
d60, d80 = s.quantile(0.6).date(), s.quantile(0.8).date()
one = timedelta(days=1)
text = f"""# Split by market close (resolution) date, UTC, 7d-horizon markets. Written {FREEZE} before any outcome statistic.
development: ["{first}", "{d60}"]
validation: ["{d60 + one}", "{d80}"]
test: ["{d80 + one}", "{last}"]
recent: ["{last + one}", "{FREEZE}"]
forward: ["{FREEZE + one}", null]
"""
(ROOT / "configs" / "splits.yaml").write_text(text)
print(text)
for name, lo, hi in [("dev", first, d60), ("val", d60 + one, d80), ("test", d80 + one, last)]:
    n = ((s.dt.date >= lo) & (s.dt.date <= hi)).sum()
    print(name, n)
