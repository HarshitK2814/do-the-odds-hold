#let d = json("/results/milestone_a/pdf_data.json")
#set document(title: "Do the odds hold? Calibration of a real-money prediction market")
#set page(paper: "a4", margin: (x: 1.7cm, top: 1.5cm, bottom: 1.4cm), numbering: "1 / 2", number-align: right)
#set text(font: "Libertinus Serif", size: 9.6pt)
#set par(justify: true, leading: 0.55em, spacing: 0.75em)
#show heading: set text(size: 10.4pt, weight: "bold")
#show heading: set block(above: 0.85em, below: 0.4em)

#align(center)[
  #text(size: 15pt, weight: "bold")[Do the odds hold?] \
  #v(1pt)
  #text(size: 10.5pt)[A pre-registered test of calibration and longshot bias in Kalshi prediction markets] \
  #v(1pt)
  #text(size: 8.3pt, fill: luma(80))[#d.date · pre-registration hash #raw(d.prereg_hash) · data revision #raw(d.revision)]
]

= Question
When a real-money prediction market prices an event at $p$, does the event happen with probability $p$? Are cheap
contracts ("longshots") overpriced? A pricing system that trades these markets needs to know where prices are
already right and where they are systematically off.

= Data
Kalshi (CFTC-regulated, real money): #d.n_trades public trades, June 2021 to #d.data_end, from the public API via
a CC-BY-4.0 archive, pinned to one revision and hashed before analysis. #d.n_eligible resolved binary markets
remain after excluding duplicates, non-binary and user-built parlay markets, voided or unresolved markets, and
markets closing in the last 14 days of the data. #d.n_7d of them traded in the 48 hours before the 7-day
horizon.

= Method (fixed in a pre-registration before any outcome statistic was computed)
- *Point-in-time price.* Price at horizon $h$ = last trade at or before close $- h$ (1, 7, 30 days); the trade must
  be within 48 h of that moment. End-of-life quotes in the market file are never used. A unit test checks that
  changing later trades does not change the horizon price.
- *Splits by close date.* Oldest 60% development, next 20% validation, latest 20% *locked test*
  (#d.test_from to #d.test_to). The code refuses to read the test period unless the pre-registration hash matches.
- *Tests.* H1: logistic calibration slope $b$ in $"logit" P(y=1) = a + b dot "logit"(p)$ differs from 1.
  H2: among prices below 0.15, realised frequency is below price. Both on the test set at 7 days.
- *Uncertainty.* All CIs resample whole events (brackets of one event are never independent), 5000 draws.
  Holm correction across five pre-registered hypotheses (H3–H5 come in the next stage), so a result counts as
  supported now only if $p < 0.01$.

= Results (locked test set, 7 days before close)
- #d.h1_sentence
- #d.h2_sentence
- Brier score #d.brier ≈ reliability #d.rel − resolution #d.res + uncertainty #d.unc (10-bin decomposition; the small remainder is within-bin variation).

#figure(image("/results/milestone_a/fig_reliability_test_7d.png", width: 70%),
  caption: [Locked test set, price 7 days before close. Points: share of markets that resolved YES in 20 price
  bins, with event-clustered 95% CIs. Line: isotonic fit. Bottom: markets per bin (log scale).])

#block(breakable: false)[#text(size: 8.6pt)[
#table(columns: (2.4fr, 1fr, 1fr, 0.8fr, 1.6fr, 1.8fr), stroke: 0.4pt + luma(170), inset: 3.2pt,
  align: (left, right, right, right, right, right),
  table.header([*Test-set slice*], [*Markets*], [*Events*], [*Brier*], [*Slope [95% CI]*], [*Gap below 15c [95% CI]*]),
  ..d.rows.flatten())
]]
Slices other than the two pre-registered tests are exploratory: no verdicts and no multiplicity correction. n/a: fewer than 200 markets or 30 events (slope), or fewer than 50 contracts below 15 cents (gap).
#if d.expl_note != "" [

#d.expl_note
]

= What this does not show
- *Calibration is not profit.* A slope below 1 suggests fading expensive YES contracts, but this is untested here: it
  needs quotes, Kalshi's fee and a pre-registered rule (next stage).
- *No trading result.* Prices are last trades, not quotes; historical bid-ask spreads and fees are not modelled
  yet. A calibration gap is not a profit until it survives the spread and Kalshi's fee
  (about $0.07 dot p(1-p)$ per contract, rounded up).
- *One venue.* Polymarket is not included (its API is not reachable from the author's network); results may not
  carry over to other venues.
- *Timing.* Horizons are measured from the actual close; markets that close early when the event happens make the
  time to close itself informative.
- *Third-party archive.* The data are a hashed copy of Kalshi's public API, not checked trade by trade against Kalshi.
- *Actively traded markets only.* A market enters a horizon only if it traded in the 48 hours before it (#d.n_7d
  markets at 7 days); most short-lived Kalshi markets never reach the 7-day horizon, so results describe actively
  traded, longer-lived markets.

= Next stage
Fee- and spread-aware test of a pre-registered fade-the-longshot rule; weather contracts priced from free NOAA
forecasts; a zero-shot time-series foundation model scored only on markets that resolve after its freeze;
a daily forward tracker; Polymarket once reachable. #d.repo_line
