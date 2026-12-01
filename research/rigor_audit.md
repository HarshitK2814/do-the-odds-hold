# Post-hoc rigor audit — 2026-12-01

This is a methodological audit after Milestone A was opened, not a new confirmatory test. Frozen preregistration, results, and historical PDF remain unchanged. Previously selected slices and this audit are exploratory; no new outcome analysis was run. Existing showcase validation reads the already-open historical panel to verify its aggregate export.

## Calibration and inference

A logistic calibration curve is `logit Pr(Y=1) = a + b logit(p)`; ideal coefficients are **a = 0 and b = 1 together**. The historical report's sentence that slope 1 is perfect calibration is incomplete. A nonzero intercept can shift all probabilities, and slope alone does not establish a longshot pattern. The future report generator now says this explicitly. Even the joint logistic condition is a model-based diagnostic, not proof of calibration at every price. Prices are clipped at 1e-6 and 1−1e-6 for the logit; complete separation or singularity can make a fit fail. The test fixture checks an analytically solvable two-price example.

The historical procedure samples event IDs with replacement, weighting all their markets together, and reports dropped failed logistic fits. H2 first restricts to the <15-cent subset, then resamples events represented there. These are market-weighted estimates, so large events contribute more rows; clusters are not equally weighted in the statistic. Bootstrap intervals assume events are sufficiently independent and exchangeable: common news, time, categories and related events can cause dependence across event IDs. Sparse bins and few events can yield misleadingly narrow or degenerate percentile intervals. The descriptive isotonic curve was fitted on the same data shown; it is not a validated forecasting improvement. Any future recalibration must be fitted only on training events and evaluated on disjoint, later events.

## Time splits and event dependence

A metadata-only audit of `horizon`, `event_ticker`, and `close_time` found **42 events spanning periods**, covering **211 rows** in the 16,192-row 7-day panel. Pair counts: development/validation 26, development/test 8, validation/test 18; a three-period event contributes to each relevant pair. Run `python scripts/audit_split_overlap.py` using the project environment. This does not read prices or outcomes. The frozen date split is at market close, not event level; event clustering within a period does not remove cross-period overlap. This finding does not quantify its impact on the historical estimates. For a new preregistration, assign entire events to chronological periods using an explicit boundary rule, drop or embargo boundary-spanning events where necessary, audit the resulting separation, and use untouched forward observations. Consider dependence across related events and calendar time as well.

## Price availability and selection

For each horizon, the price is the last YES trade with `created_time <= actual close_time − horizon`; equal timestamps use trade ID ordering. The trade may be exactly 48 hours old, and the market must have opened by the horizon. Boundary and future-trade mutation tests check this construction. It uses no end-of-life quote or volume feature. This is a historical observed transaction, not a quote available to a new order at the decision time; trade timestamps do not prove executable depth or fees. Actual close may reflect early resolution and thus is an outcome-related reference point. Settlement labels and actual close are retrospective sample and target information, not features available at entry. Coverage excludes no-trade, stale, unresolved/void, near-archive-end, parlay and other filtered markets. Reported 7-day 16,192/25,694 is conditional on having an earlier trade, not the fraction of all eligible markets.

## Brier / Murphy accounting

For price `p`, outcome `y`, bin means `p_b`, `y_b`, and overall outcome mean, the original-price Brier score equals:

`reliability − resolution + uncertainty + mean[(p − p_b)^2] − 2 mean[(p − p_b)(y − y_b)]`.

The first three terms are the exact decomposition of the **bin-mean forecast** score. The remainder can have either sign, so calling it merely a small binning error without calculating it is not generally safe. `odds.diagnostics.murphy_diagnostic` reports both within-bin components; tests use a hand-calculated varying-price example and a constant-price identity. The frozen result remains an approximation and is not rewritten.

## Sources and limits

The pinned third-party mirror and hashes establish identity of the downloaded snapshot, not fidelity, completeness, historical quote availability, settlement correctness or point-in-time completeness against Kalshi. It is one venue and selected actively traded contracts. [Wolfers and Zitzewitz](https://www.nber.org/papers/w12200) is relevant to when market prices can be interpreted as probabilities; the literature audit obtained only indexed institutional metadata/abstract, not the full paper. [Murphy (1973)](https://journals.ametsoc.org/configurable/content/journals%24002fapme%24002f12%24002f4%24002f1520-0450_1973_012_0595_anvpot_2_0_co_2.xml) is the historical decomposition reference; only indexed publisher metadata was available, so the identity above is verified algebraically and by fixtures, not claimed as a full-paper review. See the parent workspace literature audit for access details.

No historical bid/ask, fees, fill model or market impact are available here. No execution profit, slippage or capacity claim follows. A future executable study needs timestamped quotes, fees, order and fill assumptions, market capacity, and a separately frozen untouched evaluation.

## Prospective timing safeguards — review correction
The new group-safe split requires verified outcome publication/source metadata and purges earlier events whose outcomes were unavailable at later decision times. Numeric timestamps are rejected rather than guessed; sparse-bin intervals are suppressed below a configurable event minimum. These safeguards do not supply missing historical publication evidence or retrospectively validate Milestone A. Frozen results remain untouched.
