"""Estimator checks on simulated data with known answers. No real data is used."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipelines"))
from fizz.estimate import lp, mtest, nardl  # noqa: E402


def simulate(T=6000, b_pos=(0.2, 0.1), b_neg=(0.04, 0.01), seed=1):
    """y responds to x rises with total 0.30 and to falls with total 0.05, spread over months 0 and 1."""
    rng = np.random.default_rng(seed)
    dx = rng.normal(0.0, 3.0, T)
    xp, xn = np.clip(dx, 0, None), np.clip(dx, None, 0)
    dz = rng.normal(0.2, 0.3, T)
    dy = 0.1 + rng.normal(0, 0.3, T)
    dy[1:] += b_pos[0] * xp[1:] + b_pos[1] * xp[:-1] + b_neg[0] * xn[1:] + b_neg[1] * xn[:-1]
    idx = pd.date_range("1850-01-01", periods=T, freq="MS")
    return pd.DataFrame({"period": idx, "y": 100 + np.cumsum(dy), "c": 50 + np.cumsum(dx), "z": np.cumsum(dz)})


@pytest.fixture(scope="module")
def fitted():
    df = simulate()
    spec = lp.LPSpec(name="sim", y="y", drivers=["c"], controls=["z"], H=6, L=3)
    return df, spec, lp.estimate(df, spec, band_bw=7, sims=20000)


def test_lp_recovers_known_asymmetric_passthrough(fitted):
    _, _, out = fitted
    r = out["table"].set_index("h")
    assert r.loc[0, "b_pos"] == pytest.approx(0.2, abs=0.02)
    assert r.loc[0, "b_neg"] == pytest.approx(0.04, abs=0.02)
    assert r.loc[4, "b_pos"] == pytest.approx(0.30, abs=0.03)    # cumulative after the lag works through
    assert r.loc[4, "b_neg"] == pytest.approx(0.05, abs=0.03)
    assert r.loc[4, "theta"] == pytest.approx(0.25, abs=0.04)


def test_sign_convention_symmetric_case_gives_theta_near_zero():
    df = simulate(b_pos=(0.2, 0.1), b_neg=(0.2, 0.1), seed=3)
    spec = lp.LPSpec(name="sym", y="y", drivers=["c"], controls=["z"], H=4, L=3)
    r = lp.estimate(df, spec, band_bw=5, sims=5000)["table"].set_index("h")
    # symmetric pass-through means EQUAL coefficients under x- = min(x, 0)
    assert abs(r.loc[4, "theta"]) < 3 * r.loc[4, "se_theta"]
    assert r.loc[4, "b_neg"] == pytest.approx(0.30, abs=0.04)


def test_sup_t_band_is_wider_than_pointwise(fitted):
    _, _, out = fitted
    band = out["bands"]["pos_c"]
    assert band["crit_sup_t_95"] > 1.96
    assert band["crit_sup_t_95"] < 4.0


def test_romano_wolf_controls_false_rejections_under_null():
    df = simulate(b_pos=(0, 0), b_neg=(0, 0), T=600, seed=5)
    spec = lp.LPSpec(name="null", y="y", drivers=["c"], controls=["z"], H=0, L=2)
    y, X = lp.design(df, spec, 0)
    res = mtest.romano_wolf([(y, X, [("P", "pos_c"), ("N", "neg_c"), ("A", "pos_c-neg_c")])], draws=300, block=12)
    assert (res["p_romano_wolf"] >= res["p_boot_single"] - 1e-12).all()  # joint adjustment never lowers the bootstrap p
    order = res["t"].abs().sort_values(ascending=False).index
    assert res.loc[order, "p_romano_wolf"].is_monotonic_increasing      # stepdown p-values are monotone
    assert (res["p_holm"] >= res["p_raw"] - 1e-12).all()


def test_romano_wolf_finds_a_real_effect():
    df = simulate(T=900, seed=7)
    spec = lp.LPSpec(name="alt", y="y", drivers=["c"], controls=["z"], H=0, L=2)
    y, X = lp.design(df, spec, 0)
    res = mtest.romano_wolf([(y, X, [("P", "pos_c"), ("A", "pos_c-neg_c")])], draws=300, block=12).set_index("test")
    assert res.loc["P", "p_romano_wolf"] < 0.01


def test_holm_known_values():
    np.testing.assert_allclose(mtest.holm(np.array([0.01, 0.04, 0.03])), [0.03, 0.06, 0.06])


def test_end_and_start_restrictions(fitted):
    df, spec, _ = fitted
    spec2 = lp.LPSpec(**{**spec.__dict__, "start": "1900-01-01", "end": "1950-12-01"})
    y, X = lp.design(df, spec2, 3)
    assert X.index.min() >= pd.Timestamp("1900-01-01")
    assert (X.index + pd.DateOffset(months=3)).max() <= pd.Timestamp("1950-12-01")


def test_nardl_recovers_long_run_multipliers():
    rng = np.random.default_rng(11)
    T = 700
    dx = rng.normal(0, 2, T)
    Cp, Cn = np.cumsum(np.clip(dx, 0, None)), np.cumsum(np.clip(dx, None, 0))
    y = np.zeros(T)
    for t in range(1, T):   # error correction towards 0.6 C+ + 0.2 C-
        y[t] = y[t - 1] - 0.3 * (y[t - 1] - 0.6 * Cp[t - 1] - 0.2 * Cn[t - 1]) + rng.normal(0, 0.3)
    df = pd.DataFrame({"period": pd.date_range("1900-01-01", periods=T, freq="MS"), "y": y, "c": np.cumsum(dx)})
    out = nardl.run(df, "y", ["c"], start=None, maxlag=3)
    r = out["drivers"]["c"]
    assert r["L_P"] == pytest.approx(0.6, abs=0.05)
    assert r["L_N"] == pytest.approx(0.2, abs=0.05)
    assert r["wald_longrun_sym_p"] < 0.01
    assert out["bounds_p_I1"] < 0.05


def test_nardl_keeps_longest_gap_free_stretch():
    idx = pd.date_range("2000-01-01", periods=30, freq="MS")
    d = pd.DataFrame({"v": range(30)}, index=idx).drop(idx[25])   # gap near the end
    out = nardl.longest_run(d)
    assert out.index.min() == idx[0] and out.index.max() == idx[24]


def test_every_robustness_spec_has_an_explicit_start():
    from fizz.estimate.run import robustness_specs
    assert all(s.start for s in robustness_specs())


def test_joint_covariance_matches_hc1_at_zero_bandwidth(fitted):
    """With bandwidth 0 the stacked covariance must reproduce the pointwise HC1 variance (same small-sample scaling)."""
    df, spec, out = fitted
    t = out["table"]
    for h in (0, 3, 6):
        Om, hs = lp.stacked_cov(out["influence"], "theta_c", [h], 0)
        se_hc1 = t[(t.driver == "c") & (t.h == h)].se_theta.iloc[0]
        assert abs(np.sqrt(Om[0, 0]) - se_hc1) < 1e-10


def test_joint_covariance_is_symmetric_psd_and_full_rank(fitted):
    """Synthetic data: the multi-horizon covariance used for sup-t bands must be symmetric, positive semi-definite
    (Bartlett weights guarantee this) and full rank, for several bandwidths."""
    df, spec, out = fitted
    hs_all = sorted(out["table"][out["table"].driver == "c"].h.unique())
    for bw in (0, 4, 12):
        Om, hs = lp.stacked_cov(out["influence"], "theta_c", hs_all, bw)
        assert np.allclose(Om, Om.T)
        ev = np.linalg.eigvalsh(Om)
        assert ev.min() > -1e-12 * ev.max()
        assert np.linalg.matrix_rank(Om) == len(hs)
