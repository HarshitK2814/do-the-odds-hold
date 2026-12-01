import numpy as np
import pandas as pd
import pytest
from odds.rigor import group_safe_periods, clustered_reliability, execution_record_issues


def test_group_safe_straddles_gaps_and_ignores_outcomes():
    df = pd.DataFrame({'event_ticker': ['a','a','b','b','c','c','d'],
                       'close_time': ['2026-01-01','2026-01-02','2026-01-02','2026-01-03',
                                      '2026-01-03','2026-01-05','2026-01-03'], 'y': [0]*7})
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
    assert a.loc[0, 'ci_low'] == a.loc[0, 'ci_high'] == .5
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
