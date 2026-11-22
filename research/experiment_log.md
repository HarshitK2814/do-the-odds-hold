# Experiment log (append-only)

## 2026-11-22 — data source for milestone A
- Polymarket (gamma-api, clob) and Kalshi (api.elections.kalshi.com) are DNS-blocked by the local ISP
  (both resolve to 49.44.79.236; public DNS gives CloudFront addresses). Not bypassed.
- Milestone A uses Kalshi only, from the public mirror TrevorJS/kalshi-trades (CC-BY-4.0), revision
  5c622baffd0c8eeac8001ba05525803f544e4953: 154.5M trades and 17.5M markets, June 2021 – January 2026,
  collected from Kalshi's public API. Hashes in snapshot/MANIFEST.json. Polymarket deferred to milestone B.
- Market-file quote/volume columns are end-of-life snapshots and are never used (look-ahead).
