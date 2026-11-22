from datetime import datetime, timedelta, timezone

import numpy as np
import polars as pl
import pytest
import yaml
from qcore.splits import Splits, file_hash
from qcore.splits import TestPeriodLocked as PeriodLocked

from odds import confirm
from odds.calib import logit


def synthetic_panel(n=6000, slope=1.4, seed=0):
    rng = np.random.default_rng(seed)
    p = rng.integers(1, 100, n) / 100
    y = (rng.random(n) < 1 / (1 + np.exp(-slope * logit(p)))).astype(np.int8)
    start = datetime(2024, 1, 1, tzinfo=timezone.utc)
    close = [start + timedelta(hours=int(h)) for h in np.sort(rng.integers(0, 24 * 365, n))]
    return pl.DataFrame({"ticker": [f"T{i}" for i in range(n)], "event_ticker": [f"E{i // 3}" for i in range(n)],
                         "horizon": "7d", "close_time": close, "p": p, "y": y,
                         "category": "other", "cum_contracts": rng.integers(1, 1000, n)})


@pytest.fixture
def setup(tmp_path, monkeypatch):
    splits = {"development": ["2024-01-01", "2024-07-31"], "validation": ["2024-08-01", "2024-10-15"],
              "test": ["2024-10-16", "2024-12-31"], "recent": ["2025-01-01", "2025-06-30"],
              "forward": ["2025-07-01", None]}
    (tmp_path / "splits.yaml").write_text(yaml.safe_dump(splits))
    prereg = tmp_path / "prereg.md"
    prereg.write_text("frozen")
    monkeypatch.delenv("PREREG_HASH", raising=False)
    return Splits.from_dict(splits), prereg


def test_test_period_locked_without_hash(setup):
    sp, prereg = setup
    with pytest.raises(PeriodLocked):
        confirm.load_period(synthetic_panel(), sp, "test", prereg)


def test_h1_h2_on_unlocked_test(setup, monkeypatch):
    sp, prereg = setup
    monkeypatch.setenv("PREREG_HASH", file_hash(prereg))
    df = confirm.load_period(synthetic_panel(), sp, "test", prereg)
    assert df.index.min() >= np.datetime64("2024-10-16")
    r1 = confirm.h1(df, n_boot=300)
    assert r1["slope_ci95"][0] < r1["slope"] < r1["slope_ci95"][1]
    assert r1["n_events"] <= r1["n_markets"] == len(df)
    assert "n_failed_draws" in r1 and r1["n_failed_draws"] == 0
    r2 = confirm.h2(df, n_boot=300)
    assert r2["n_markets"] == int((df["p"] < 0.15).sum()) and r2["gap"] < 0  # slope 1.4 => longshots overpriced


def test_verdict_thresholds():
    assert confirm.verdict(0.004) == "supported"
    assert confirm.verdict(0.02) == "pending final Holm"
    assert confirm.verdict(0.2) == "not supported"


def test_describe_small_slice_skips_fits(setup):
    sp, prereg = setup
    df = confirm.load_period(synthetic_panel(), sp, "development", prereg).head(20)
    d = confirm.describe(df, n_boot=50, seed=0)
    assert d["n_markets"] == 20 and np.isnan(d["slope"])
