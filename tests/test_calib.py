# tests/test_calib.py
import numpy as np
import pytest

from odds import calib


def simulate(n, a, b, rng):
    p = rng.integers(1, 100, n) / 100.0
    true = 1 / (1 + np.exp(-(a + b * calib.logit(p))))
    return p, (rng.random(n) < true).astype(float)


def test_fit_recovers_parameters():
    p, y = simulate(200_000, 0.2, 1.3, np.random.default_rng(0))
    a, b = calib.calibration_fit(p, y)
    assert a == pytest.approx(0.2, abs=0.03) and b == pytest.approx(1.3, abs=0.03)


def test_grouped_fit_equals_row_level_fit():
    p, y = simulate(3_000, -0.1, 0.8, np.random.default_rng(1))
    assert np.allclose(calib.calibration_fit(p, y), calib.fit_logistic(calib.logit(p), y), atol=1e-8)


def test_calibrated_market_has_slope_one():
    p, y = simulate(200_000, 0.0, 1.0, np.random.default_rng(2))
    assert calib.calibration_fit(p, y)[1] == pytest.approx(1.0, abs=0.03)


def test_cluster_draws_keep_clusters_whole_and_are_seeded():
    clusters = np.repeat(np.arange(50), 4)
    w1 = list(calib.cluster_weight_draws(clusters, 3, seed=5))
    w2 = list(calib.cluster_weight_draws(clusters, 3, seed=5))
    assert all(np.array_equal(a, b) for a, b in zip(w1, w2))
    for w in w1:
        assert np.all(w.reshape(50, 4).std(axis=1) == 0)  # every row of a cluster gets the same weight
        assert w.reshape(50, 4)[:, 0].sum() == 50          # 50 clusters drawn with replacement


def test_clustered_ci_wider_than_iid_when_rows_duplicate():
    rng = np.random.default_rng(1)
    p_c = np.full(200, 0.10)
    y_c = (rng.random(200) < 0.10).astype(float)
    p, y = np.repeat(p_c, 50), np.repeat(y_c, 50)
    wide = calib.bootstrap_longshot(p, y, np.repeat(np.arange(200), 50), n_boot=400, seed=0)
    narrow = calib.bootstrap_longshot(p, y, np.arange(len(p)), n_boot=400, seed=0)
    assert np.std(wide) > 3 * np.std(narrow)


def test_longshot_gap_value():
    p = np.array([0.05, 0.10, 0.50])
    y = np.array([0.0, 1.0, 1.0])
    assert calib.longshot_gap(p, y) == pytest.approx(((0 - 0.05) + (1 - 0.10)) / 2)


def test_murphy_identity_exact_when_price_constant_in_bins():
    p, y = simulate(50_000, 0.3, 1.2, np.random.default_rng(3))
    edges = np.linspace(0, 1, 11)
    centres = (edges[:-1] + edges[1:]) / 2
    p_binned = centres[np.clip(np.searchsorted(edges, p, side="right") - 1, 0, 9)]
    m = calib.murphy(p_binned, y, edges)
    assert m["brier"] == pytest.approx(m["reliability"] - m["resolution"] + m["uncertainty"], abs=1e-12)


def test_reliability_zero_when_frequency_equals_price():
    p = np.array([0.2] * 5 + [0.8] * 5)
    y = np.array([1, 0, 0, 0, 0, 1, 1, 1, 1, 0], float)
    assert calib.murphy(p, y)["reliability"] == pytest.approx(0.0, abs=1e-12)
    t = calib.reliability_table(p, y, np.linspace(0, 1, 11))
    assert t["n"].sum() == 10 and t.loc[t["n"] > 0, "freq"].tolist() == [0.2, 0.8]


def test_bin_freq_bootstrap_shape():
    p, y = simulate(2_000, 0, 1, np.random.default_rng(4))
    d = calib.bootstrap_bin_freq(p, y, np.arange(2_000) // 10, np.linspace(0, 1, 21), n_boot=50, seed=0)
    assert d.shape == (50, 20)


def test_p_values():
    assert calib.two_sided_p(np.full(999, 2.0), 1.0) == pytest.approx(2 / 1000)
    assert calib.two_sided_p(np.linspace(0, 2, 1001), 1.0) > 0.9
    assert calib.one_sided_p_ge(np.full(999, -0.1), 0.0) == pytest.approx(1 / 1000)


def test_p_values_ignore_nan_draws():
    assert calib.two_sided_p(np.r_[np.full(999, 2.0), np.nan], 1.0) == pytest.approx(2 / 1000)


def test_holm_known_example():
    adj = calib.holm({"a": 0.01, "b": 0.04, "c": 0.03})
    assert adj == pytest.approx({"a": 0.03, "c": 0.06, "b": 0.06})


def test_bootstrap_calibration_shapes_and_centre():
    p, y = simulate(20_000, 0.0, 1.2, np.random.default_rng(5))
    d = calib.bootstrap_calibration(p, y, np.arange(len(p)) // 5, n_boot=200, seed=3)
    assert d["intercept"].shape == (200,) and d["slope"].shape == (200,)
    assert np.all(np.isfinite(d["intercept"])) and np.all(np.isfinite(d["slope"]))
    assert np.median(d["slope"]) == pytest.approx(calib.calibration_fit(p, y)[1], abs=0.05)


def test_weighted_fit_with_unit_weights_equals_unweighted():
    p, y = simulate(3_000, 0.1, 0.9, np.random.default_rng(6))
    assert np.allclose(calib._Grouped(p, y).fit(np.ones(len(p))), calib.calibration_fit(p, y), atol=1e-10)


def test_degenerate_fit_returns_nan():
    p = np.full(100, 0.3)
    y = np.r_[np.ones(50), np.zeros(50)]
    assert all(np.isnan(v) for v in calib.calibration_fit(p, y))
    assert all(np.isnan(v) for v in calib.fit_logistic(np.array([-1.0, -1, 1, 1]), np.array([0.0, 0, 1, 1])))
