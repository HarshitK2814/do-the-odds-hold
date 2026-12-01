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

## 2026-11-22 — prereg frozen
- PREREG_HASH: `ca33eaade2ae` (commit `a5d8282`, message "prereg: freeze")
- Splits (close date, UTC, 7d markets): development 2021-07-12 to 2025-09-21; validation 2025-09-22 to 2025-11-09; test 2025-11-10 to 2026-01-15; recent 2026-01-16 to 2026-11-22; forward from 2026-11-23.
- Market counts: dev 9793, val 3229, test 3170 (total 16192).

## 2026-11-22 — clarifications to the frozen pre-registration (wording only, no design change)
- Data section says "only Kalshi has a public archive mirror". More precisely: Polymarket mirrors exist on Hugging Face,
  but as raw on-chain trade dumps (~279 GB) without a ready per-market resolution join; too large for the milestone A
  deadline. Deferred to milestone B.
- H2 says "Draws where the fit fails ... are dropped". H2 has no model fit; its statistic (weighted mean of y − p) is
  always defined, so no H2 draw is dropped. The sentence applies to H1 only.

## 2026-11-22 — milestone A confirmatory run
Code commit `2f1ca49`, run once on the locked test (PREREG_HASH `ca33eaade2ae`), `scripts/run_milestone_a.py 5000`, 8 s, no crash, no fixes.
- **H1**: slope 0.871, 95% CI [0.785, 0.960]; intercept -0.202, CI [-0.316, -0.090]; 3170 markets, 981 events; two-sided p = 0.0044; verdict **supported** (below the Holm-safe 0.01). Failed bootstrap draws: 0 of 5000.
- **H2** (p < 0.15): mean price 0.0490, frequency 0.0512, gap (freq - price) +0.0022, 95% CI [-0.0126, 0.0198], one-sided 95% upper bound 0.0164; 899 markets, 320 events; p = 0.595; verdict **not supported**. Failed draws: 0.
- Murphy (7d test): Brier 0.1601, reliability 0.00174, resolution 0.07586, uncertainty 0.23447.
- Costs/slippage: not applicable (calibration study, no PnL). Exploratory slices in `results/milestone_a/exploratory.csv` are labelled exploratory.

## 2026-11-22 — clarifications and milestone A self-check
- Exploratory minimum sizes (set in code before the test was read, commit 2f1ca49): slope needs ≥ 200 markets, ≥ 30 events and ≥ 2 distinct prices; gap needs ≥ 50 contracts below 15c; otherwise n/a.
- H2's bootstrap resamples the events that contain at least one market priced below 15c (the subset is formed first, then whole events are resampled). This is the natural reading of the prereg's "among markets with p < 0.15".
- The exploratory 1-day note was added after the results were seen (commit 3081dff); it is labelled as such in the PDF.
- Spec self-check: snapshot frozen (MANIFEST, revision 5c622baffd0c) ✓; prereg committed (a5d8282) before results (512fd97) ✓; H1/H2 on locked test with CI, counts, p, verdict ✓; look-ahead tests pass ✓; PDF 2 pages with limitations, no names ✓; own .venv + constraints.txt ✓; not pushed ✓.
- Open for milestone B: Polymarket access; quotes and Kalshi fees for H3; H4 forecaster; H5 weather fair value; forward GitHub Action; site; CI; robustness using scheduled expiry for early-closing markets; category rule clean-up (^SB, "other" 36%, mention markets).
