import numpy as np
import pandas as pd
import pytest

from odds.diagnostics import murphy_diagnostic, split_overlap


def test_murphy_hand_calculated_within_bin_remainder():
    # One bin: original score .25; bin-mean score .34.
    r = murphy_diagnostic([.1, .3], [0, 1], [0, 1])
    assert r['brier'] == pytest.approx(.25)
    assert r['within_bin_variance'] == pytest.approx(.01)
    assert r['within_bin_covariance'] == pytest.approx(.05)
    assert r['remainder'] == pytest.approx(-.09)
    assert r['brier'] == pytest.approx(r['reliability'] - r['resolution'] + r['uncertainty'] + r['remainder'])


def test_split_overlap_counts_events_and_rows_without_outcomes():
    df = pd.DataFrame({'event_ticker': ['a','a','b','c','c'], 'period': ['development','test','test','validation','validation']})
    r = split_overlap(df)
    assert r['events_crossing_periods'] == 1
    assert r['rows_in_crossing_events'] == 2
    assert r['period_pairs'] == {'development | test': 1}


def test_split_overlap_rejects_missing_event():
    with pytest.raises(ValueError):
        split_overlap(pd.DataFrame({'event_ticker': [None], 'period': ['test']}))



def test_logistic_fit_matches_two_group_closed_form():
    # Empirical rates 1/4 and 3/4 at prices 1/4 and 3/4 give a=0, b=1.
    from odds.calib import calibration_fit
    assert calibration_fit([.25]*4 + [.75]*4, [1,0,0,0,1,1,1,0]) == pytest.approx((0, 1), abs=1e-10)


def test_murphy_constant_forecasts_have_no_remainder():
    r = murphy_diagnostic([.2,.2,.8,.8], [0,1,1,0], [0,.5,1])
    assert r['remainder'] == pytest.approx(0, abs=1e-15)
    assert r['brier'] == pytest.approx(r['reliability'] - r['resolution'] + r['uncertainty'])
