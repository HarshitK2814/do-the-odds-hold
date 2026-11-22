# Milestone A results (locked test, 7 days before close)

Pre-registration hash `ca33eaade2ae`. Test period 2025-11-10 to 2026-01-15.

## Confirmatory

- Calibration slope 0.87 (95% CI 0.78 to 0.96; 3,170 markets in 981 events; p = 0.004); intercept -0.20 (95% CI -0.32 to -0.09). A slope of 1 is perfect calibration. The point estimates put the fitted curve below the diagonal for prices above about 0.17: there, YES contracts resolved less often than their price. Below 15 cents there is no significant gap (H2). H1: supported.
- Contracts priced below 15 cents (899 markets in 320 events): mean price 0.049, realised frequency 0.051, gap +0.002 (95% CI -0.013 to +0.020; one-sided p = 0.595). H2: not supported. No evidence that cheap contracts are overpriced.

Brier score 0.1601 ≈ reliability 0.0017 − resolution 0.0759 + uncertainty 0.2345 (10-bin decomposition; the small remainder is within-bin variation).

## Exploratory (no verdicts, no multiplicity correction)

Exploratory, not pre-registered: one day before close (41,060 markets in 11,326 events), contracts priced below 15 cents resolved YES 0.009 less often than their price (95% CI 0.005 to 0.014) — a hypothesis for the next stage, not a result. Chosen after seeing the table; one of about 20 uncorrected intervals; the 1-day and 7-day samples overlap.

| Slice | Markets | Events | Brier | Slope [95% CI] | Gap <15c [95% CI] |
|---|---|---|---|---|---|
| All, 7 days (pre-registered) | 3,170 | 981 | 0.160 | 0.87 [0.78, 0.96] | 0.002 [-0.013, 0.020] |
| All, 1 day | 41,060 | 11,326 | 0.162 | 0.93 [0.91, 0.96] | -0.009 [-0.014, -0.005] |
| All, 30 days | 318 | 119 | 0.156 | 0.72 [0.52, 0.97] | 0.017 [-0.030, 0.083] |
| Crypto (category), 7 days | 23 | 14 | 0.201 | n/a | n/a |
| Culture (category), 7 days | 212 | 42 | 0.116 | 0.94 [0.71, 1.25] | -0.014 [-0.041, 0.028] |
| Economy (category), 7 days | 62 | 15 | 0.116 | n/a | n/a |
| Finance (category), 7 days | 173 | 22 | 0.193 | n/a | n/a |
| Other (category), 7 days | 803 | 227 | 0.122 | 1.01 [0.83, 1.25] | -0.006 [-0.029, 0.023] |
| Politics (category), 7 days | 308 | 32 | 0.185 | 0.98 [0.70, 1.32] | n/a |
| Sports (category), 7 days | 1,537 | 618 | 0.182 | 0.77 [0.64, 0.89] | 0.022 [-0.002, 0.069] |
| Weather (category), 7 days | 52 | 11 | 0.045 | n/a | n/a |
| Low (liquidity), 7 days | 2,057 | 760 | 0.171 | 0.81 [0.71, 0.91] | 0.015 [-0.005, 0.042] |
| Mid (liquidity), 7 days | 655 | 327 | 0.144 | 1.00 [0.85, 1.19] | -0.024 [-0.044, 0.001] |
| High (liquidity), 7 days | 458 | 212 | 0.134 | 0.98 [0.79, 1.28] | -0.006 [-0.033, 0.028] |

Figure: `results/milestone_a/fig_reliability_test_7d.png`.
