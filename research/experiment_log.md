# Experiment log (append-only)

## 2026-11-22 — data source for milestone A
- Polymarket (gamma-api, clob) and Kalshi (api.elections.kalshi.com) are DNS-blocked by the local ISP
  (both resolve to 49.44.79.236; public DNS gives CloudFront addresses). Not bypassed.
- Milestone A uses Kalshi only, from the public mirror TrevorJS/kalshi-trades (CC-BY-4.0), revision
  5c622baffd0c8eeac8001ba05525803f544e4953: 154.5M trades and 17.5M markets, June 2021 – January 2026,
  collected from Kalshi's public API. Hashes in snapshot/MANIFEST.json. Polymarket deferred to milestone B.
- Market-file quote/volume columns are end-of-life snapshots and are never used (look-ahead).

## 2026-11-22 — panel build counts

Output of scripts/build_panel.py (counts only; no outcome statistics computed). Category YAML extended after audit (top-80 series by 7d count now all tagged; added a "culture" category).

```json
{
  "data_start": "2021-06-30 20:09:14.185137+00:00",
  "data_end": "2026-01-29 05:27:17.012139+00:00",
  "n_trades": 154505005,
  "markets": {
    "raw_rows": 17464713,
    "duplicate_tickers": 0,
    "unresolved_or_void_by_result": {
      "": 1513129,
      "scalar": 2892
    },
    "non_binary": 0,
    "parlay": 12970969,
    "unresolved_or_void": 129822,
    "near_data_end": 355290,
    "eligible": 4008632
  },
  "horizons": {
    "1d": {
      "priced": 138005,
      "stale": 14792,
      "not_open": 0,
      "kept": 123213
    },
    "7d": {
      "priced": 25694,
      "stale": 9502,
      "not_open": 0,
      "kept": 16192
    },
    "30d": {
      "priced": 11218,
      "stale": 5676,
      "not_open": 0,
      "kept": 5542
    }
  },
  "events_7d": 5340
}
```
