"""Audit close-date split overlap using only 7d horizon/event/close metadata."""
from pathlib import Path
import pandas as pd
import polars as pl
import yaml
from odds.diagnostics import split_overlap

root = Path(__file__).resolve().parents[1]
panel = pl.read_parquet(root / 'data/panel.parquet', columns=['horizon', 'event_ticker', 'close_time'])
df = panel.filter(pl.col('horizon') == '7d').to_pandas()
dates = pd.to_datetime(df.close_time, utc=True).dt.date
df['period'] = None
for period, (lo, hi) in yaml.safe_load((root / 'configs/splits.yaml').read_text()).items():
    mask = dates >= pd.Timestamp(lo).date()
    if hi is not None:
        mask &= dates <= pd.Timestamp(hi).date()
    if df.loc[mask, 'period'].notna().any():
        raise ValueError('overlapping split dates')
    df.loc[mask, 'period'] = period
print('7d markets:', len(df))
print(split_overlap(df))
