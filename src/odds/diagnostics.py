"""Post-hoc diagnostics; no access to or alteration of frozen results."""
from itertools import combinations

import numpy as np
import pandas as pd

from odds.calib import _bin, murphy


def murphy_diagnostic(p, y, edges):
    """Exact identity with bin-mean Murphy terms and within-bin variance/covariance."""
    p, y, edges = np.asarray(p, float), np.asarray(y, float), np.asarray(edges, float)
    if (p.ndim != 1 or y.shape != p.shape or not len(p) or len(edges) < 2
            or not np.all(np.diff(edges) > 0) or not np.all(np.isfinite(p))
            or not np.all(np.isin(y, [0, 1])) or np.any((p < edges[0]) | (p > edges[-1]))):
        raise ValueError('invalid prices, outcomes or bin edges')
    bins = _bin(p, edges)
    n = np.bincount(bins, minlength=len(edges)-1)
    means_p = np.bincount(bins, weights=p, minlength=len(n)) / np.maximum(n, 1)
    means_y = np.bincount(bins, weights=y, minlength=len(n)) / np.maximum(n, 1)
    dp, dy = p - means_p[bins], y - means_y[bins]
    variance = float(np.mean(dp * dp))
    covariance = float(np.mean(dp * dy))
    return {**murphy(p, y, edges), 'within_bin_variance': variance,
            'within_bin_covariance': covariance, 'remainder': variance - 2 * covariance}


def split_overlap(df):
    """Count event overlap between assigned periods; inputs contain metadata only."""
    if df[['event_ticker', 'period']].isna().any().any() or (df['event_ticker'] == '').any():
        raise ValueError('event and period must be present')
    groups = df.groupby('event_ticker')['period'].agg(lambda x: sorted(set(x)))
    crossing = groups[groups.map(len) > 1]
    pairs = {}
    for periods in crossing:
        for a, b in combinations(periods, 2):
            key = f'{a} | {b}'
            pairs[key] = pairs.get(key, 0) + 1
    return {'events_crossing_periods': len(crossing),
            'rows_in_crossing_events': int(df['event_ticker'].isin(crossing.index).sum()),
            'period_pairs': dict(sorted(pairs.items()))}
