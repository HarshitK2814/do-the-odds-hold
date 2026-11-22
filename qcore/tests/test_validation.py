import numpy as np
import pandas as pd

from qcore import validation as v


def _noise(T=1000, N=20, seed=0):
    rng = np.random.default_rng(seed)
    return pd.DataFrame(rng.normal(0, 0.01, (T, N)))


def test_psr_is_half_at_own_sharpe():
    r = pd.Series(np.random.default_rng(1).normal(0.001, 0.01, 2000))
    sr = r.mean() / r.std(ddof=1)
    assert abs(v.probabilistic_sharpe(r, sr) - 0.5) < 1e-9


def test_expected_max_sharpe_grows_with_trials():
    a, b = v.expected_max_sharpe(10, 0.01), v.expected_max_sharpe(1000, 0.01)
    assert 0 < a < b
    assert v.expected_max_sharpe(1, 0.01) == 0.0


def test_dsr_below_psr():
    r = pd.Series(np.random.default_rng(2).normal(0.0008, 0.01, 2500))
    assert v.deflated_sharpe(r, 100, 0.002) < v.probabilistic_sharpe(r, 0.0)


def test_pbo_noise_near_half():
    out = v.pbo_cscv(_noise(), n_blocks=10)
    assert out["n_combinations"] == 252
    assert 0.25 < out["pbo"] < 0.75


def test_pbo_dominant_strategy_low():
    M = _noise(seed=3)
    M[0] += 0.002
    assert v.pbo_cscv(M, n_blocks=10)["pbo"] < 0.1


def test_cpcv_counts_and_purge():
    splits = list(v.cpcv_splits(600, n_groups=6, k_test=2, purge=5, embargo=10))
    assert len(splits) == 15
    for tr, te, g in splits:
        assert len(np.intersect1d(tr, te)) == 0
        for gi in g:
            lo = gi * 100
            hi = lo + 99
            assert not np.isin(np.arange(max(0, lo - 5), min(600, hi + 11)), tr).any()


def test_cpcv_paths_cover_every_point_once():
    idx = pd.RangeIndex(600)
    gi = v.group_index(idx, 6)
    oos = {g: pd.Series(1.0, index=idx[np.concatenate([gi[k] for k in g])])
           for _, _, g in v.cpcv_splits(600, 6, 2)}
    paths = v.cpcv_paths(oos, 6, 2, gi)
    assert len(paths) == 5
    for p in paths:
        assert p.index.equals(idx)


def test_spa_and_stepm_find_the_real_winner():
    rng = np.random.default_rng(4)
    bench = pd.Series(rng.normal(0, 0.01, 1500))
    models = pd.DataFrame(rng.normal(0, 0.01, (1500, 5)), columns=list("abcde"))
    models["e"] += 0.003
    assert v.spa_pvalue(bench, models)["consistent"] < 0.05
    assert v.romano_wolf(bench, models) == ["e"]
