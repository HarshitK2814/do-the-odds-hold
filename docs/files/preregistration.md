# Pre-registration: are real-money prediction markets calibrated? (milestone A)

Frozen 2026-11-22, before any outcome statistic (Brier score, calibration fit, realised frequency, longshot gap)
was computed on any part of the data. Hash = sha256[:12] of this file, exported as PREREG_HASH to unlock the test
period in code. Deviations are logged in `research/experiment_log.md`; this file is never edited.

## Question
When a real-money prediction market prices an event at p, does it happen with probability p? Are cheap
contracts (longshots) overpriced?

## Data (fixed)
- Venue: Kalshi (CFTC-regulated, real money). Polymarket is deferred to milestone B: both venues' APIs are
  blocked by the local ISP, and only Kalshi has a public archive mirror. Manifold (play money) is not used here.
- Source: public mirror `TrevorJS/kalshi-trades` (CC-BY-4.0) of Kalshi's public API, revision
  `5c622baffd0c8eeac8001ba05525803f544e4953`; manifest hash `9aaa0915d7a2`. Trades from 2021-06-30
  to 2026-01-29.
- Universe: binary markets with result `yes` or `no`. Excluded and counted: duplicate tickers, non-binary
  markets, user-built multi-leg parlays (series code starting `KXMVE`), unresolved or voided markets (any other
  result), markets closing within 14 days of the last trade in the data (settlement may be missing).
- Never used: the market file's bid, ask, last price, volume, open interest and status columns (they are
  end-of-life snapshots).

## Point-in-time price (fixed)
- Horizon moment t_h = close_time − h, h ∈ {1 day, 7 days, 30 days}. Price = YES price of the last trade with
  created_time ≤ t_h (ties broken by trade id), in dollars. The market enters horizon h only if that trade is
  within 48 hours before t_h and the market had opened by t_h.
- Each market enters once per horizon, priced from the YES side. Primary horizon: 7 days.
- Cluster for all confidence intervals: `event_ticker` (markets in one event, e.g. brackets of one number,
  are never treated as independent).

## Splits (by close date, UTC; 7d-horizon markets)
development 2021-07-12 to 2025-09-21, validation 2025-09-22 to 2025-11-09, **locked test 2025-11-10 to 2026-01-15**, recent 2026-01-16 to 2026-11-22 (not in the snapshot), forward
2026-11-23 onward. Milestone A computes nothing on development or validation before the test is read: the design above
comes from the spec, not from the data.

## Hypotheses
Family for Holm correction: H1–H5, m = 5, fixed now. H3 (fee-aware fade-the-longshot P&L), H4
(foundation-model forecaster, forward period) and H5 (weather fair value, forward period) are defined in a
pre-registration addendum before any of their data are read (milestone B); if any is not run it still counts
in m. A p-value below 0.05/5 = 0.01 is rejected under Holm whatever H3–H5 give, so milestone A verdicts are:
**supported** if p < 0.01; **pending final Holm** if 0.01 ≤ p < 0.05; **not supported** if p ≥ 0.05.

- **H1 (calibration, 7 days).** On the locked test, the logistic calibration slope b in
  logit P(y = 1) = a + b · logit(p) differs from 1. Test: two-sided event-clustered bootstrap (resample events
  with replacement, 5000 draws, seed 20261122). Draws where the fit fails (a degenerate resample) are dropped and their number is reported. p = 2 · min(share of draws ≤ 1, share ≥ 1) with +1
  correction. Report a, b, 95% percentile CIs, markets, events.
- **H2 (longshot bias, 7 days).** On the locked test, among markets with p < 0.15, the mean of (y − p) is
  below 0 (realised frequency below price). Test: one-sided event-clustered bootstrap (5000 draws, seed
  20261123). Draws where the fit fails (a degenerate resample) are dropped and their number is reported. p = share of draws ≥ 0 with +1 correction. Report mean price, realised frequency, gap, 95% CI,
  markets, events.

## Exploratory (labelled, no verdicts, no multiplicity correction)
Brier score and Murphy decomposition (10 equal bins); reliability curve (20 equal bins with event-clustered
95% CIs, 1000 draws, plus isotonic fit); slope and gap by horizon (1d, 30d), by category (rules in
`configs/categories.yaml`, hash `1a89fc128cfe`: economy, weather, sports, finance, crypto, politics, culture,
other), by liquidity tercile (contracts traded up to t_h; cut points from the development period), and
descriptive development/validation numbers.

## Known limitations (stated in every write-up)
- Trade prices, not quotes: the historical bid-ask is not in the data, so no trading or P&L claim is made here.
- close_time is the actual close; markets that close early when the event happens are measured relative to
  that close (resolution timing is itself informative).
- One venue; the mirror is a third-party copy of the public API (hashed, but not verified against Kalshi).
- Only markets that traded in the 48 hours before the horizon moment enter (7 days: 16,192 of 25,694 priced markets kept): results describe actively traded markets.
