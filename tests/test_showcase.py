"""Meaningful checks of the aggregate export and its frozen inputs."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl
import pytest
from qcore.splits import Splits, file_hash
from qcore.splits import TestPeriodLocked as PeriodLocked
import yaml

from odds.calib import bootstrap_bin_freq, reliability_table
from odds.confirm import load_period
from odds.showcase import EDGES, SEED, aggregate, sha256

ROOT = Path(__file__).resolve().parents[1]


def test_bootstrap_resamples_events_not_independent_rows():
    df = pd.DataFrame({'p': [.2]*6, 'y': [0,0,0,1,1,1], 'event_ticker': ['A']*3+['B']*3})
    result = aggregate(df, n_boot=200)
    b = next(b for b in result['bins'] if b['n'])
    assert b['n'] == 6 and b['events'] == 2 and b['freq'] == .5
    # Resampling two perfectly dependent events permits all-zero and all-one samples.
    assert b['ci95'] == [0., 1.]
    assert b['valid_draws'] == 200
    assert all(b['price'] is None and b['ci95'] is None for b in result['bins'] if not b['n'])
    json.dumps(result, allow_nan=False)


def test_empty_slice_is_null_not_false_precision():
    df = pd.DataFrame({'p': [], 'y': [], 'event_ticker': []})
    a = aggregate(df, n_boot=30)
    assert a['n'] == a['events'] == 0
    assert all(b['n'] == 0 and b['ci95'] is None and b['valid_draws'] == 0 for b in a['bins'])


def test_boundary_bins_match_statistics():
    df = pd.DataFrame({'p': [0, .05, .5, .95, 1.], 'y': [0,0,1,1,1], 'event_ticker': list('ABCDE')})
    result = aggregate(df, n_boot=30)
    assert sum(b['n'] for b in result['bins']) == len(df)
    assert result['bins'][0]['n'] == 1
    assert result['bins'][1]['n'] == 1
    assert result['bins'][-1]['price'] == pytest.approx(1.)


def test_real_export_matches_panel_and_frozen_headline(monkeypatch):
    payload = json.loads((ROOT / 'docs/showcase.json').read_text())
    headline = json.loads((ROOT / 'results/milestone_a/headline.json').read_text())
    assert payload['headline'] == headline
    assert payload['provenance']['panel_sha256'] == sha256(ROOT / 'data/panel.parquet')
    assert payload['provenance']['prereg_sha256'] == sha256(ROOT / 'research/preregistration.md')
    assert payload['provenance']['headline_sha256'] == sha256(ROOT / 'results/milestone_a/headline.json')
    panel = pl.read_parquet(ROOT / 'data/panel.parquet')
    splits = Splits.from_dict(yaml.safe_load((ROOT / 'configs/splits.yaml').read_text()))
    prereg = ROOT / 'research/preregistration.md'
    monkeypatch.delenv('PREREG_HASH', raising=False)
    with pytest.raises(PeriodLocked):
        load_period(panel, splits, 'test', prereg)
    monkeypatch.setenv('PREREG_HASH', file_hash(prereg))
    for horizon in ['1d','7d','30d']:
        df = load_period(panel, splits, 'test', prereg, horizon=horizon)
        for category, exported in payload['slices'][horizon].items():
            sub = df if category == 'all' else df[df.category == category]
            table = reliability_table(sub.p, sub.y, EDGES)
            assert exported['n'] == len(sub) == sum(b['n'] for b in exported['bins'])
            assert exported['events'] == sub.event_ticker.nunique()
            for b, (_, row) in zip(exported['bins'], table.iterrows()):
                assert b['n'] == row.n
                if b['n']:
                    assert b['price'] == pytest.approx(row.mean_price)
                    assert b['freq'] == pytest.approx(row.freq)
                    assert 0 <= b['ci95'][0] <= b['ci95'][1] <= 1
                    assert b['events'] <= b['n']
                else:
                    assert b['price'] is b['freq'] is b['ci95'] is None
    # Independent reproduction of all 20 primary-bin intervals, using the export's exact seed.
    df = load_period(panel, splits, 'test', prereg)
    draws = bootstrap_bin_freq(df.p, df.y, df.event_ticker, EDGES, 1000, SEED)
    for i,b in enumerate(payload['slices']['7d']['all']['bins']):
        finite = draws[:,i][np.isfinite(draws[:,i])]
        assert b['ci95'] == pytest.approx(np.quantile(finite,[.025,.975]))
    # The public export contains only aggregates, no raw tickers, titles or individual trades.
    text = json.dumps(payload)
    for key in ['"ticker":','"event_ticker":','"trade_id":','"title":','"last_time":']:
        assert key not in text
