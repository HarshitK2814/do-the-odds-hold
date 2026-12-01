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
    assert "at about 0.17" in s
    assert "overconfident" not in s and "slightly more often" not in s


def test_h2_not_supported_adds_plain_sentence():
    s = report.h2_sentence(dict(H2, verdict="not supported"))
    assert s.endswith("No evidence that cheap contracts are overpriced.")


HEAD = {"h1": {"slope": 0.871, "slope_ci95": [0.785, 0.960]},
        "h2": {"gap": 0.0022, "gap_ci95": [-0.0126, 0.0198]}}


def _row(period="test", horizon="7d", st="all", sl="all", gap=-0.01, lo=-0.02, hi=0.0):
    return {"period": period, "horizon": horizon, "slice_type": st, "slice": sl, "n_markets": 10, "n_events": 5,
            "brier": 0.1, "slope": 1.1, "slope_lo": 1.0, "slope_hi": 1.2, "gap": gap, "gap_lo": lo, "gap_hi": hi}


def test_pdf_rows_only_test_period():
    expl = pd.DataFrame([_row(horizon="1d"), _row(period="development", horizon="1d", gap=np.nan, lo=np.nan, hi=np.nan)])
    rows = report.pdf_rows(expl, HEAD)
    assert len(rows) == 1 and rows[0][0] == "All, 1 day" and rows[0][-1] == "-0.010 [-0.020, 0.000]"


def test_pdf_rows_7d_all_uses_headline():
    rows = report.pdf_rows(pd.DataFrame([_row()]), HEAD)
    assert rows[0][0] == "All, 7 days (pre-registered)"
    assert rows[0][4] == "0.87 [0.79, 0.96]"
    assert rows[0][5] == "0.002 [-0.013, 0.020]"


def test_exploratory_note():
    s = report.exploratory_note(pd.DataFrame([_row(horizon="1d", gap=-0.009, lo=-0.014, hi=-0.005)]))
    assert "0.009" in s and "not pre-registered" in s and "less often" in s and "0.005 to 0.014" in s
    assert "Chosen after seeing the table" in s
    assert report.exploratory_note(pd.DataFrame([_row(horizon="1d", gap=-0.009, lo=-0.014, hi=0.005)])) == ""
    assert "more often" in report.exploratory_note(pd.DataFrame([_row(horizon="1d", gap=0.01, lo=0.005, hi=0.02)]))


def test_h1_interpretation_requires_intercept_and_slope():
    s = report.h1_sentence(dict(H1, intercept=2.0, slope=1.21))
    assert 'intercept 0' in s and 'slope 1' in s
    assert 'cheap contracts too dear' not in s
