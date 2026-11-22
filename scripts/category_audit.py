"""Top series by number of 7d-horizon markets, with assigned category. Uses no outcome or price columns."""
from pathlib import Path

import polars as pl

ROOT = Path(__file__).resolve().parents[1]
p = pl.read_parquet(ROOT / "data" / "panel.parquet", columns=["series", "category", "horizon", "title"])
top = (p.filter(pl.col("horizon") == "7d").group_by(["series", "category"])
       .agg(n=pl.len(), example=pl.col("title").first()).sort("n", descending=True).head(80))
with pl.Config(tbl_rows=80, fmt_str_lengths=60):
    print(top)
    print(p.filter(pl.col("horizon") == "7d").group_by("category").len().sort("len", descending=True))
