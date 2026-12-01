"""Prospective research safeguards; independent of the frozen Milestone A workflow."""
from __future__ import annotations

import numpy as np
import pandas as pd

from odds.calib import _bin, bootstrap_bin_freq, reliability_table


def group_safe_periods(metadata: pd.DataFrame, periods: dict) -> pd.Series:
    """Assign entire events only when every close is in the same [start, end) period.

    Input must contain every market in each event, including outside the windows. Boundary
    events and events outside the windows are excluded (NA). No outcomes are inspected.
    """
    m = metadata[["event_ticker", "close_time"]].copy()
    if m["event_ticker"].isna().any() or (m["event_ticker"].astype(str).str.strip() == "").any():
        raise ValueError("event IDs must be present")
    m["close_time"] = pd.to_datetime(m["close_time"], utc=True, errors="raise")
    if m["close_time"].isna().any():
        raise ValueError("close times must be present")
    windows = []
    for name, (start, end) in periods.items():
        a, b = pd.to_datetime(start, utc=True), pd.to_datetime(end, utc=True)
        if pd.isna(a) or pd.isna(b) or a >= b:
            raise ValueError("invalid period")
        windows.append((name, a, b))
    windows.sort(key=lambda x: x[1])
    if any(windows[i][2] > windows[i+1][1] for i in range(len(windows)-1)):
        raise ValueError("overlapping periods")
    labels = pd.Series(pd.NA, index=m.index, dtype="object")
    # Positional operations also work when the source index contains duplicates.
    labels = np.full(len(m), None, dtype=object)
    for name, a, b in windows:
        mask = ((m.close_time >= a) & (m.close_time < b)).to_numpy()
        labels[mask] = name
    temp = pd.DataFrame({"event": m.event_ticker.to_numpy(), "period": labels})
    safe = temp.groupby("event", sort=False, dropna=False)["period"].transform(
        lambda s: s.notna().all() and s.nunique() == 1).to_numpy()
    labels[~safe] = None
    return pd.Series(labels, index=metadata.index, name="period", dtype="object")


def clustered_reliability(p, y, events, edges, n_boot=1000, seed=0):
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
    table = reliability_table(p, y, edges)
    bins = _bin(p, edges)
    draws = bootstrap_bin_freq(p, y, events, edges, n_boot, seed)
    table["events"] = [len(np.unique(events[bins == i])) for i in range(len(edges)-1)]
    table["valid_draws"] = np.isfinite(draws).sum(axis=0)
    table["empty_draws"] = n_boot - table.valid_draws
    intervals = [np.quantile(d[np.isfinite(d)], [0.025, 0.975]) if np.isfinite(d).any()
                 else [np.nan, np.nan] for d in draws.T]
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
            value = pd.to_datetime(record.get(field), utc=True, errors="raise")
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
