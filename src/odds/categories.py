"""Map Kalshi series codes to broad categories (exploratory slicing only)."""
from __future__ import annotations

import re
from pathlib import Path

import polars as pl
import yaml


def load_rules(path: str | Path) -> dict[str, list[str]]:
    return yaml.safe_load(Path(path).read_text())


def category_of(series: str, rules: dict[str, list[str]]) -> str:
    code = series.upper()
    code = code[2:] if code.startswith("KX") else code
    for cat, patterns in rules.items():
        if any(re.search(p, code) for p in patterns):
            return cat
    return "other"


def add_category(df: pl.DataFrame, rules: dict[str, list[str]]) -> pl.DataFrame:
    mapping = {s: category_of(s, rules) for s in df["series"].unique().to_list()}
    return df.with_columns(category=pl.col("series").replace_strict(mapping, return_dtype=pl.Utf8))
