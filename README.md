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
