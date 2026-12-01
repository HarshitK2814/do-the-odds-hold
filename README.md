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
