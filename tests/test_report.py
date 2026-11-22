import numpy as np
import pandas as pd

from odds import report

H1 = {"n_markets": 12345, "n_events": 2345, "slope": 1.21, "slope_ci95": [1.10, 1.33], "intercept": 0.02,
      "intercept_ci95": [-0.05, 0.09], "p": 0.0002, "verdict": "supported"}
H2 = {"n_markets": 4000, "n_events": 900, "mean_price": 0.071, "freq": 0.052, "gap": -0.019,
      "gap_ci95": [-0.028, -0.010], "p": 0.03, "verdict": "pending final Holm"}


def test_fmt_p():
    assert report.fmt_p(0.0002) == "p < 0.001"
    assert report.fmt_p(0.0312) == "p = 0.031"


def test_sentences_state_numbers_counts_and_verdict():
    s1 = report.h1_sentence(H1)
    assert "1.21" in s1 and "1.10" in s1 and "12,345" in s1 and "2,345" in s1 and "supported" in s1
    assert "longshot" in s1  # slope > 1 interpretation
    assert "intercept 0.02 (95% CI -0.05 to 0.09)" in s1
    s2 = report.h2_sentence(H2)
    assert "0.071" in s2 and "0.052" in s2 and "pending final Holm" in s2 and "4,000" in s2
    assert "No evidence" not in s2


def test_h1_slope_below_one_states_intercept_and_crossing():
    h = dict(H1, slope=0.871, slope_ci95=[0.78, 0.96], intercept=-0.202, intercept_ci95=[-0.32, -0.09])
    s = report.h1_sentence(h)
    assert "intercept -0.20 (95% CI -0.32 to -0.09)" in s
    assert "crosses the diagonal at a price of about 0.17" in s
    assert "less often than their price" in s


def test_h2_not_supported_adds_plain_sentence():
    s = report.h2_sentence(dict(H2, verdict="not supported"))
    assert s.endswith("No evidence that cheap contracts are overpriced.")


def test_pdf_rows_only_test_period():
    expl = pd.DataFrame([
        {"period": "test", "horizon": "7d", "slice_type": "all", "slice": "all", "n_markets": 10, "n_events": 5,
         "brier": 0.1, "slope": 1.1, "slope_lo": 1.0, "slope_hi": 1.2, "gap": -0.01, "gap_lo": -0.02, "gap_hi": 0.0},
        {"period": "development", "horizon": "7d", "slice_type": "all", "slice": "all", "n_markets": 10,
         "n_events": 5, "brier": 0.1, "slope": 1.1, "slope_lo": 1.0, "slope_hi": 1.2, "gap": np.nan,
         "gap_lo": np.nan, "gap_hi": np.nan},
    ])
    rows = report.pdf_rows(expl)
    assert len(rows) == 1 and rows[0][0] == "All, 7 days" and rows[0][-1] == "-0.010 [-0.020, 0.000]"
