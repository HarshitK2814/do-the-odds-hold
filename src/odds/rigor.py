"""Prospective research safeguards; independent of the frozen Milestone A workflow."""
from __future__ import annotations

import numbers
import re

import numpy as np
import pandas as pd

from odds.calib import _bin, bootstrap_bin_freq, reliability_table


def _timestamp(value):
    """Parse a scalar timestamp without guessing units for numeric values."""
    if (isinstance(value, (numbers.Number, np.number)) or
            isinstance(value, str) and re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", value.strip())):
        raise ValueError("numeric timestamps require explicit conversion with units")
    result = pd.to_datetime(value, utc=True, errors="raise")
    if not isinstance(result, pd.Timestamp) or pd.isna(result):
        raise ValueError("missing or invalid timestamp")
    return result


def group_safe_periods(metadata: pd.DataFrame, periods: dict, embargo="0s") -> pd.Series:
    """Assign events by close, then purge prior events unavailable at later decisions.

    Requires complete event metadata, decision timestamps, verified outcome publication
    timestamps and sources. Embargo is a nonnegative duration before later decisions.
    """
    required = ["event_ticker", "close_time", "decision_time", "outcome_published_time",
                "outcome_source", "outcome_verified"]
    if not set(required).issubset(metadata.columns):
        raise ValueError("complete decision and verified outcome timing metadata required")
    m = metadata[required].copy().reset_index(drop=True)
    if m.event_ticker.isna().any() or (m.event_ticker.astype(str).str.strip() == "").any():
        raise ValueError("event IDs must be present")
    if (m.outcome_source.map(lambda x: not isinstance(x, str) or not x.strip()).any() or
            not m.outcome_verified.map(lambda x: isinstance(x, (bool, np.bool_)) and bool(x)).all()):
        raise ValueError("verified outcome publication source required")
    for column in ("close_time", "decision_time", "outcome_published_time"):
        m[column] = pd.to_datetime([_timestamp(x) for x in m[column]], utc=True)
    if (m.outcome_published_time <= m.decision_time).any():
        raise ValueError("outcome must be published after its decision")
    if isinstance(embargo, numbers.Number):
        raise ValueError("embargo requires explicit units")
    gap = pd.Timedelta(embargo)
    if pd.isna(gap) or gap < pd.Timedelta(0):
        raise ValueError("embargo must be a nonnegative duration")
    windows = []
    for name, (start, end) in periods.items():
        a, b = _timestamp(start), _timestamp(end)
        if a >= b:
            raise ValueError("invalid period")
        windows.append((name, a, b))
    windows.sort(key=lambda x: x[1])
    if any(windows[i][2] > windows[i+1][1] for i in range(len(windows)-1)):
        raise ValueError("overlapping periods")
    labels = np.full(len(m), None, dtype=object)
    for name, a, b in windows:
        labels[((m.close_time >= a) & (m.close_time < b)).to_numpy()] = name
    temp = pd.DataFrame({"event": m.event_ticker, "period": labels})
    safe = temp.groupby("event", sort=False)["period"].transform(
        lambda s: s.notna().all() and s.nunique() == 1).to_numpy()
    labels[~safe] = None
    # Boundaries use the original later candidates, even if subsequently purged.
    candidates = labels.copy()
    for i, (name, _, _) in enumerate(windows):
        later = np.isin(candidates, [w[0] for w in windows[i+1:]])
        if not later.any():
            continue
        cutoff = m.loc[later, "decision_time"].min() - gap
        prior = candidates == name
        unsafe = prior & ((m.decision_time > cutoff) | (m.outcome_published_time > cutoff)).to_numpy()
        bad_events = m.loc[unsafe, "event_ticker"]
        labels[m.event_ticker.isin(bad_events).to_numpy()] = None
    return pd.Series(labels, index=metadata.index, name="period", dtype="object")


def clustered_reliability(p, y, events, edges, n_boot=1000, seed=0, min_events=2):
    """Market-weighted bin frequencies, event bootstrap intervals, and sparse-bin diagnostics."""
    p, y, events, edges = np.asarray(p, float), np.asarray(y, float), np.asarray(events), np.asarray(edges, float)
    if not (len(p) == len(y) == len(events)) or not len(p):
        raise ValueError("nonempty arrays of equal length required")
    if (not np.isfinite(p).all() or not np.isin(y, [0, 1]).all() or
        np.any((p < 0) | (p > 1)) or pd.isna(events).any() or
        any(not str(event).strip() for event in events)):
        raise ValueError("invalid prices, outcomes, or event IDs")
    if len(edges) < 2 or not np.isfinite(edges).all() or edges[0] != 0 or edges[-1] != 1 or np.any(np.diff(edges) <= 0):
        raise ValueError("edges must increase from 0 to 1")
    if n_boot < 1:
        raise ValueError("n_boot must be positive")
    if isinstance(min_events, bool) or not isinstance(min_events, numbers.Integral) or min_events < 2:
        raise ValueError("min_events must be an integer of at least 2")
    table = reliability_table(p, y, edges)
    bins = _bin(p, edges)
    draws = bootstrap_bin_freq(p, y, events, edges, n_boot, seed)
    table["events"] = [len(np.unique(events[bins == i])) for i in range(len(edges)-1)]
    table["valid_draws"] = np.isfinite(draws).sum(axis=0)
    table["empty_draws"] = n_boot - table.valid_draws
    intervals = [np.quantile(d[np.isfinite(d)], [0.025, 0.975]) if np.isfinite(d).any() and table.events.iloc[i] >= min_events
                 else [np.nan, np.nan] for i, d in enumerate(draws.T)]
    table["ci_low"], table["ci_high"] = np.asarray(intervals).T
    return table


def execution_record_issues(record: dict) -> list[str]:
    """Validate provenance/timing, not executability or the correctness of a fee amount.

    Required UTC-compatible timestamps: quote source and receipt, decision, fee publication
    and effective window, plus outcome publication. A missing field is an issue, never zero.
    """
    issues = []
    fields = ("quote_time", "quote_received_time", "decision_time", "fee_published_time",
              "fee_effective_start", "fee_effective_end", "outcome_published_time")
    times = {}
    for field in fields:
        try:
            value = _timestamp(record.get(field))
            if value is None or pd.isna(value):
                raise ValueError()
            times[field] = value
        except (ValueError, TypeError, OverflowError):
            issues.append(f"missing or invalid {field}")
    def check(keys, condition, message):
        if all(k in times for k in keys) and not condition():
            issues.append(message)
    check(("quote_time", "quote_received_time", "decision_time"),
          lambda: times["quote_time"] <= times["quote_received_time"] <= times["decision_time"], "quote unavailable at decision")
    check(("fee_published_time", "decision_time"), lambda: times["fee_published_time"] <= times["decision_time"], "fee not published at decision")
    check(("fee_effective_start", "fee_effective_end", "decision_time"),
          lambda: times["fee_effective_start"] <= times["decision_time"] < times["fee_effective_end"], "fee not effective at decision")
    check(("outcome_published_time", "decision_time"), lambda: times["outcome_published_time"] > times["decision_time"], "outcome available by decision")
    for field in ("quote_source", "fee_source", "fee_rule", "settlement_source", "settlement_status"):
        if not isinstance(record.get(field), str) or not record[field].strip():
            issues.append(f"missing {field}")
    if record.get("settlement_status") not in (None, "", "yes", "no"):
        issues.append("non-binary or unsettled outcome; exclude from binary scoring")
    try:
        bid, ask = float(record["yes_bid"]), float(record["yes_ask"])
        if not (0 <= bid <= ask <= 1):
            raise ValueError()
    except (KeyError, ValueError, TypeError):
        issues.append("missing or invalid YES bid/ask")
    return issues
