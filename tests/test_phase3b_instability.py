"""Phase 3b checks on simulated data with known answers. No real data is used."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipelines"))
from fizz.estimate import instability as ins, lp  # noqa: E402


def test_null_distribution_is_internally_consistent():
    """Finite-sample sup-Wald with iid data and no break should match the simulated asymptotic null."""
    rng = np.random.default_rng(7)
    crit = np.quantile(ins.sup_wald_null(2), 0.95)
    stats = []
    for _ in range(150):
        n = 300
        X = np.column_stack([np.ones(n), rng.normal(size=n), rng.normal(size=n)])
        y = X @ np.array([1.0, 0.5, -0.3]) + rng.normal(size=n)
        stats.append(ins.sup_wald_xy(y, X, [1, 2])["stat"])
    reject = np.mean(np.array(stats) > crit)
    assert 0.0 <= reject <= 0.13        # nominal 5%; 150 draws gives a wide band


def test_null_grows_with_restrictions_and_less_trimming():
    q = {p: np.quantile(ins.sup_wald_null(p), 0.95) for p in (1, 2, 6)}
    assert q[1] < q[2] < q[6]
    assert np.quantile(ins.sup_wald_null(1, trim=0.05), 0.95) > q[1]
    assert q[1] > 3.84                   # sup over dates must exceed the fixed-date chi2(1) value


def test_detects_a_known_break_and_dates_it():
    rng = np.random.default_rng(3)
    n = 400
    x = rng.normal(size=n)
    X = np.column_stack([np.ones(n), x])
    beta = np.where(np.arange(n) >= 240, 1.0, 0.2)
    y = 0.5 + beta * x + rng.normal(scale=0.5, size=n)
    r = ins.sup_wald_xy(y, X, [1])
    assert r["p_asy"] < 0.01
    assert abs(r["argmax"] - 240) <= 10


def _sim_lp(T=900, brk=None, seed=1):
    rng = np.random.default_rng(seed)
    dx = rng.normal(0.0, 3.0, T)
    xp, xn = np.clip(dx, 0, None), np.clip(dx, None, 0)
    bp = np.full(T, 0.3)
    if brk is not None:
        bp[brk:] = 0.9
    dy = 0.1 + rng.normal(0, 0.3, T) + bp * xp + 0.05 * xn
    idx = pd.date_range("1900-01-01", periods=T, freq="MS")
    return pd.DataFrame({"period": idx, "y": 100 + np.cumsum(dy), "c": 50 + np.cumsum(dx),
                         "z": np.cumsum(rng.normal(0.2, 0.3, T))})


def test_sup_wald_on_lp_design_finds_break_date():
    df = _sim_lp(brk=500)
    spec = lp.LPSpec(name="sim", y="y", drivers=["c"], controls=["z"], H=0, L=2, month_dummies=False)
    r = ins.sup_wald(df, spec, ["c"], h=0)
    assert r["restrictions"] == 2 and r["p_asymptotic"] < 0.01
    assert abs((pd.Timestamp(r["break_date"]) - df.period[500]).days) < 20 * 31


def test_rolling_windows_have_the_right_span_and_track_a_break():
    df = _sim_lp(brk=500)
    spec = lp.LPSpec(name="sim", y="y", drivers=["c"], controls=["z"], H=0, L=2, start="1901-01-01",
                     month_dummies=False)
    r = ins.rolling(df, spec, h=0, years=15, step=12)
    span = pd.to_datetime(r.window_end) - pd.to_datetime(r.window_start)
    assert (span.dt.days.between(15 * 365 - 40, 15 * 365)).all()
    early = r[pd.to_datetime(r.window_end) < df.period[500]]
    late = r[pd.to_datetime(r.window_start) >= df.period[500]]
    assert abs(early.b_pos.mean() - 0.3) < 0.05 and abs(late.b_pos.mean() - 0.9) < 0.05


def test_fast_path_matches_augmented_ols_hc1_and_nw():
    rng = np.random.default_rng(0)
    n = 200
    X = np.column_stack([np.ones(n), rng.normal(size=(n, 4))])
    y = X @ np.ones(5) + rng.normal(size=n) * (1 + np.abs(X[:, 1]))
    j = 90
    Z = X[:, [1, 2]].copy()
    Z[:j] = 0
    Xa = np.hstack([X, Z])
    b, u, A = lp._ols(y, Xa)
    for bw, V in ((None, lp._hc1(Xa, u, A)), (5, lp._nw(Xa, u, A, 5))):
        w = b[[5, 6]] @ np.linalg.pinv(V[np.ix_([5, 6], [5, 6])]) @ b[[5, 6]]
        assert np.isclose(ins.sup_wald_xy(y, X, [1, 2], nw_bw=bw)["path"][j], w, rtol=1e-8)


def test_bootstrap_pvalue_is_uniformish_without_break_and_small_with_one():
    rng = np.random.default_rng(11)
    n = 240
    x = rng.normal(size=n)
    X = np.column_stack([np.ones(n), x])
    y0 = 1 + 0.5 * x + rng.normal(size=n)
    assert ins.sup_wald_xy(y0, X, [1], boot=99, block=12)["p_boot"] > 0.05
    y1 = 1 + np.where(np.arange(n) >= 150, 1.5, 0.5) * x + rng.normal(size=n)
    assert ins.sup_wald_xy(y1, X, [1], boot=99, block=12)["p_boot"] <= 0.02


def test_oil_check_reading_rule():
    from fizz.estimate.run_oil_check import verdict, specs
    R = lambda e, t, p: pd.Series({"estimate": e, "t": t, "p_boot_single": p})
    assert verdict(R(0.1, 2.5, 0.01), R(0.1, 2.2, 0.03)).startswith("pass-through")
    assert verdict(R(0.04, 2.5, 0.01), R(0.1, 1.0, 0.3)).startswith("no evidence")
    assert verdict(R(0.08, 1.5, 0.12), R(0.1, 1.0, 0.3)).startswith("no evidence")
    assert verdict(R(0.08, 1.8, 0.07), R(0.1, 1.0, 0.3)) == "inconclusive"
    assert verdict(R(0.1, 2.5, 0.01), None).startswith("not decided")
    assert verdict(R(0.04, 1.0, 0.4), None).startswith("no evidence")
    assert [s.name for s in specs(False)] == ["C1_S1_pre_break"]
    assert all(s.start for s in specs(True)) and len(specs(True)) == 3


def test_export_site_reads_outputs_without_recomputing(tmp_path, monkeypatch):
    from fizz import export_site as ex
    if not (ex.OUT / "primary_tests.csv").exists():
        import pytest
        pytest.skip("no estimation outputs in this checkout")
    tests = ex.tests_json()
    raw = pd.read_csv(ex.OUT / "primary_tests.csv")
    assert [t["id"] for t in tests] == list(raw.test)
    assert all(abs(t["estimate"] - e) < 1e-4 for t, e in zip(tests, raw.estimate))
    assert "S1_primary" in ex.irf_json()
    assert ex.count_specifications() > 0
