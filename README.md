# Do the odds hold?

Pre-registered calibration study of a real-money prediction market (Kalshi). Research artifact, not trading advice.

| | |
|---|---|
| Question | Does a price of p mean probability p? Are longshots overpriced? |
| Data | Kalshi public trades via CC-BY-4.0 mirror `TrevorJS/kalshi-trades`, pinned revision, hashes in `snapshot/MANIFEST.json` |
| Pre-registration | `research/preregistration.md` (hash in `research/experiment_log.md`) |
| Results | `research/results_milestone_a.md`, `pdf/milestone_a.pdf` |
| Headline (locked test, 7 days) | Calibration slope and longshot gap with event-clustered CIs: see research/results_milestone_a.md |

## Reproduce
```bash
python -m venv .venv && .venv/Scripts/python -m pip install -c constraints.txt -e qcore -e ".[dev]"
.venv/Scripts/python -m odds.cli quick                 # synthetic check, no data
.venv/Scripts/python scripts/fetch_snapshot.py         # 5.7 GB
export PREREG_HASH=ca33eaade2ae
.venv/Scripts/python -m odds.cli full
```

## Graphical showcase

Build with `.venv/Scripts/python scripts/build_showcase.py`. Open `docs/index.html` for the rotatable 3D atlas, 2D detail, category filters, observed-bin intervals and research downloads. See `docs/README.md` for static deployment. From the parent workspace, `python website/build.py` integrates it into Filed & Tested. The export computes descriptive aggregates from the already-opened historical panel; frozen research results are not rewritten.

## Research rigor and interpretation

The frozen Milestone A test was already opened. Its preregistered results are historical, and all follow-up and slice comparisons are exploratory; they cannot support new confirmatory claims. See [the post-hoc rigor audit](research/rigor_audit.md) for the split overlap, score identity, source and timing limitations. The historical report's statement that slope 1 alone is perfect calibration is incomplete: the intercept must also be 0. The displayed isotonic curve is an in-sample descriptive fit, not an out-of-sample recalibration result.

The signal is the last YES trade at or before actual close minus the horizon (up to 48 hours old), not an executable quote. The archive has no historical bid/ask or fee-aware fills, so calibration is not evidence of an executable profit, and costs, slippage and capacity have not been estimated.

```powershell
.\.venv\Scripts\python scripts/audit_split_overlap.py  # metadata only, no outcomes
.\.venv\Scripts\python -m pytest tests qcore/tests -q
```

The full showcase test checks previously opened historical data against its saved aggregate export; it makes no new statistical claim. The showcase is an intentional static presentation of existing results.

## Prospective methods (added after Milestone A)

The code in `src/odds/rigor.py` is a toolkit for a **new**, separately preregistered study. It does not change the historical split, regenerate frozen outputs, or convert already opened observations into a confirmatory sample. Use a genuinely untouched later sample, freeze the research question, periods, exclusions, estimator and evaluation before viewing its outcomes, and record access and decisions. No data were downloaded for this iteration.

### Event-safe chronological assignment

`group_safe_periods(metadata, periods)` takes only `event_ticker` and `close_time`. Periods are UTC half-open `[start, end)` windows; overlapping or invalid windows and missing IDs/timestamps fail. It retains an event only if **every supplied market** has a close in the same window. A boundary-spanning event, or an event partly outside the windows or in a gap, is excluded in full. It returns row-aligned labels or `None`, deterministically and without consulting outcomes. Supply the complete event universe, including rows outside the study windows, before filtering prices, horizons, settlement or outcomes; incomplete event metadata can conceal overlap. Date cutoffs and an optional embargo must be fixed before outcomes; the function does not enforce an embargo, and dropping events can change the population. Actual close can itself reflect early resolution: select using a pre-specified scheduled timestamp where available and explicitly disclose the timestamp used. Distinct event IDs may still share news and dependence. Do not replace the frozen original split with this rule or interpret a rerun on opened data as confirmation.

Example with synthetic metadata only:

```python
import pandas as pd
from odds.rigor import group_safe_periods, clustered_reliability
m = pd.DataFrame({'event_ticker': ['A', 'B'], 'close_time': ['2026-01-02', '2026-02-02']})
periods = {'train': ('2026-01-01', '2026-02-01'), 'test': ('2026-02-01', '2026-03-01')}
labels = group_safe_periods(m, periods)
table = clustered_reliability([.2, .8], [0, 1], ['A', 'B'], [0, .5, 1], n_boot=1000, seed=7)
```

### Reliability and uncertainty

`clustered_reliability` uses fixed bins including 0 and 1, whole-event resampling with replacement, and market-weighted frequency within each bin. It reports market count, unique event count, percentile interval, and valid/empty bootstrap draws. Empty bins have no interval; a resample with no markets in a bin is excluded for that bin. Few events, many empty draws, or identical outcomes can produce unstable or degenerate intervals. These intervals assume event clusters are sufficiently independent; common calendar shocks or related event IDs may require a preplanned larger cluster or time-block method. They are descriptive, not simultaneous confidence bands or a new hypothesis test. The existing Milestone A bootstrap and saved figures remain unchanged.

### Quotes, fees, and settlement

`execution_record_issues(record)` checks explicit timestamps and provenance for a proposed record: quote source time <= receipt <= decision; fee publication <= decision and decision within the fee's half-open effective window; outcome publication strictly after decision; nonempty source, fee rule, settlement status, and valid YES bid <= ask. It rejects missing values rather than inventing fees, and flags void, unsettled or non-binary outcomes. A clean record is **not** proof of execution or of a correct fee. The caller must verify the source's clock, correction/version history and quote freshness, record sizes/depth, direction, order arrival and fills, identify contract rules and settlement revisions, and calculate the applicable market-specific maker/taker charges and rounding as effective at the trade. No fill, slippage, impact, financing or capacity model is supplied. Historical last trades are not quotes, and there is no historical executable P&L here. Do not infer trade direction from price alone. An outcome published after the decision may be revised; retain each publication and revision timestamp and distinguish initial from final settlement.

### Primary sources checked 2026-12-01

- [Tetlock, *Liquidity and Prediction Market Efficiency* (2008)](https://business.columbia.edu/sites/default/files-efs/pubfiles/3098/Tetlock_SSRN_Liquidity_and_Efficiency.pdf), abstract and introduction, pp. 1–4: short-horizon TradeSports sample; liquidity and adverse selection motivate stratification, not a universal rule.
- [Le, *Decomposing Crowd Wisdom* (2026), arXiv v2](https://arxiv.org/abs/2602.19520), abstract: calibration differs by domain, horizon and venue; a large trade count does not imply independent events. Preliminary preprint.
- [Dubach, *Anatomy of a Decentralized Prediction Market* (2026), arXiv v2](https://arxiv.org/abs/2604.24366), abstract: order-book depth and ingestion delays matter; findings are sample/venue-specific. Preliminary preprint.
- [Gemini Space Station Q3 2026 Form 10-Q](https://www.sec.gov/Archives/edgar/data/2055592/000205559226000074/gemi-20260930.htm), Part II, Item 1A, risk factor beginning “There can be no assurance that Gemini Predictions…”: describes the platform and subsidiary Gemini Titan's DCM license. This is an operator disclosure, not a forecasting strategy, fill model or evidence of returns.
- [Kalshi API help](https://help.kalshi.com/en/articles/13823854-kalshi-api), API overview: describes public market data and order books. [Kalshi July 7, 2026 fee schedule](https://kalshi.com/docs/kalshi-fee-schedule.pdf), pp. 1–2, Trading Fees and Maker Fees: fee multipliers, rounding and exceptions are version dependent. Do not assume this version applies at another timestamp.

### Data access and reproduction

No acquisition was performed. The existing `scripts/fetch_snapshot.py` refers to a third-party mirror; the pinned manifest identifies bytes, not venue accuracy, historical completeness or permission to use. Before running it or collecting prospective public API data, independently verify the current venue and mirror terms, permitted use/redistribution, rates, geographic and account restrictions, fees, historical quote and settlement coverage, and timestamp semantics. Public availability or a listed repository license alone does not establish all required rights. Store source, terms version, retrieval time, content hash, gaps and revisions. A future prospective feed must separately record exchange and local receipt times. Run the synthetic fixtures and full suite with the commands above; no network or fresh market data is required for the added tests.

### Prospective timing safeguards (2026-12-01 review correction)

The event-disjoint split helper now requires `decision_time`, verified `outcome_published_time`, `outcome_source`, and boolean `outcome_verified` metadata. It purges whole earlier events whose outcomes were unavailable at the earliest later decision, with an optional explicit-duration embargo. Complete event metadata is required; this does not recover missing historical settlement-publication times, and the original archived split remains unchanged. Do not fabricate publication times from market close dates.

Numeric timestamps (including numeric strings) are rejected rather than guessed as nanoseconds. Convert Unix seconds explicitly before passing timezone-aware values. Clustered reliability intervals are suppressed below a configurable minimum event count (at least two); even larger small samples can still produce unreliable percentile intervals. This threshold is a prospective safeguard, not a retroactive preregistration.
