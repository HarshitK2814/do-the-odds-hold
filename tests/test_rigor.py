import numpy as np
import pandas as pd
import pytest
from odds.rigor import group_safe_periods, clustered_reliability, execution_record_issues


def test_group_safe_straddles_gaps_and_ignores_outcomes():
    df = pd.DataFrame({'event_ticker': ['a','a','b','b','c','c','d'],
                       'close_time': ['2026-01-01','2026-01-02','2026-01-02','2026-01-03',
                                      '2026-01-03','2026-01-05','2026-01-03'], 'y': [0]*7})
    df['decision_time'] = ['2025-12-01']*6 + ['2026-01-02T12:00Z']
    df['outcome_published_time'] = ['2026-01-02T00:00Z']*6 + ['2026-01-04T00:00Z']
    df['outcome_source'] = 'verified archive'
    df['outcome_verified'] = True
    periods = {'train': ('2026-01-01','2026-01-03'), 'test': ('2026-01-03','2026-01-05')}
    got = group_safe_periods(df, periods)
    assert got.tolist() == ['train','train',None,None,None,None,'test']
    df.y = 1
    assert got.equals(group_safe_periods(df, periods))
    with pytest.raises(ValueError):
        group_safe_periods(df, {'a': ('2026-01-01','2026-01-04'), 'b': ('2026-01-03','2026-01-05')})


def test_clustered_bins_count_events_and_empty_draws():
    a = clustered_reliability([.1,.1,.9], [0,1,1], ['a','a','b'], [0,.5,1], 200, 7)
    assert a.events.tolist() == [1,1]
    assert a.n.tolist() == [2,1]
    assert (a.empty_draws > 0).all()
    assert a[['ci_low', 'ci_high']].isna().all().all()
    assert a.equals(clustered_reliability([.1,.1,.9], [0,1,1], ['a','a','b'], [0,.5,1], 200, 7))
    with pytest.raises(ValueError):
        clustered_reliability([.1], [0], [None], [0,1])


def test_execution_timing_and_missing_outcomes():
    r = dict(quote_time='2026-01-01T00:00Z', quote_received_time='2026-01-01T00:01Z',
             decision_time='2026-01-01T00:02Z', fee_published_time='2025-12-01Z',
             fee_effective_start='2025-12-01T00:00Z', fee_effective_end='2026-02-01T00:00Z',
             outcome_published_time='2026-01-02T00:00Z', quote_source='feed', fee_source='schedule',
             fee_rule='versioned', settlement_source='venue', settlement_status='yes', yes_bid=.4, yes_ask=.5)
    r['fee_published_time'] = '2025-12-01T00:00Z'
    assert execution_record_issues(r) == []
    r.update(quote_received_time='2026-01-01T00:03Z', settlement_status='void', fee_published_time=None)
    issues = execution_record_issues(r)
    assert 'quote unavailable at decision' in issues
    assert any('unsettled' in x for x in issues)
    assert 'missing or invalid fee_published_time' in issues


def timing_fixture():
    return pd.DataFrame({
        'event_ticker': ['a', 'a', 'b', 'c'],
        'close_time': ['2026-01-10', '2026-01-11', '2026-01-12', '2026-02-10'],
        'decision_time': ['2026-01-01', '2026-01-02', '2026-01-02', '2026-01-15'],
        'outcome_published_time': ['2026-01-14', '2026-01-16', '2026-01-15', '2026-02-11'],
        'outcome_source': ['archive'] * 4, 'outcome_verified': [True] * 4,
    }, index=[3, 3, 1, 1])


def test_publication_purge_entire_event_and_embargo():
    m = timing_fixture()
    windows = {'train': ('2026-01-01', '2026-02-01'), 'test': ('2026-02-01', '2026-03-01')}
    assert group_safe_periods(m, windows).tolist() == [None, None, 'train', 'test']
    assert group_safe_periods(m, windows, embargo='1 day').tolist() == [None, None, None, 'test']
    m.loc[m.event_ticker == 'a', 'outcome_published_time'] = '2026-01-14'
    assert group_safe_periods(m, windows, embargo='1 day').tolist() == ['train', 'train', None, 'test']
    m.loc[m.event_ticker == 'b', 'decision_time'] = '2026-01-16'
    m.loc[m.event_ticker == 'b', 'outcome_published_time'] = '2026-01-17'
    assert group_safe_periods(m, windows).tolist() == ['train', 'train', None, 'test']


@pytest.mark.parametrize('column,value', [
    ('decision_time', None), ('outcome_published_time', None),
    ('outcome_verified', False), ('outcome_verified', 'true'), ('outcome_source', ''),
    ('close_time', 1700000000), ('decision_time', '1700000000'),
    ('outcome_published_time', 1700000000.0),
])
def test_missing_unverified_or_numeric_timing_fails_closed(column, value):
    m = timing_fixture()
    m[column] = m[column].astype(object)
    m.iloc[0, m.columns.get_loc(column)] = value
    with pytest.raises(ValueError):
        group_safe_periods(m, {'train': ('2026-01-01', '2026-02-01')})


def test_numeric_period_and_execution_timestamps_rejected():
    with pytest.raises(ValueError):
        group_safe_periods(timing_fixture(), {'train': (1700000000, '2026-02-01')})
    assert 'missing or invalid decision_time' in execution_record_issues({'decision_time': 1700000000})


def test_multiple_later_periods_and_negative_embargo():
    m = timing_fixture()
    m.loc[m.event_ticker == 'c', 'close_time'] = '2026-03-10'
    m.loc[m.event_ticker == 'c', 'decision_time'] = '2026-01-13'
    windows = {'train': ('2026-01-01', '2026-02-01'), 'validation': ('2026-02-01', '2026-03-01'),
               'test': ('2026-03-01', '2026-04-01')}
    assert group_safe_periods(m, windows).tolist() == [None, None, None, 'test']
    with pytest.raises(ValueError):
        group_safe_periods(m, windows, embargo='-1 day')


def test_bootstrap_minimum_is_configurable_and_never_one():
    args = ([.1, .2, .8], [0, 1, 1], ['a', 'b', 'c'], [0, .5, 1])
    table = clustered_reliability(*args, n_boot=100, min_events=2)
    assert np.isfinite(table.loc[0, 'ci_low'])
    assert np.isnan(table.loc[1, 'ci_low'])
    assert clustered_reliability(*args, n_boot=100, min_events=3).ci_low.isna().all()
    for bad in (1, 0, 2.5, True):
        with pytest.raises(ValueError):
            clustered_reliability(*args, n_boot=10, min_events=bad)
