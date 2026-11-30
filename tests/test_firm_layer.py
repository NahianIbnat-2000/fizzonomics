"""Firm-layer estimator checks on a simulated panel with known answers. No real data."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipelines"))
from fizz.estimate import firm  # noqa: E402


def sim(lam_total=(-0.30, 0.0), units=9, T=64, seed=0, cluster_shock=0.0):
    """Margins respond to E_i * xbar with lambda split evenly over lags 0..4 (sum = lam_total)."""
    rng = np.random.default_rng(seed)
    q = pd.period_range("2008Q1", periods=T + 6, freq="Q")
    xb = pd.DataFrame({"a": rng.normal(0, 8, len(q)), "b": rng.normal(0, 8, len(q))}, index=q.astype(str))
    cost_share = np.linspace(35, 70, units)
    rows = []
    for i in range(units):
        Ec = (cost_share[i] - cost_share.mean()) / 10
        ue = rng.normal(0, cluster_shock)
        for t in range(5, T + 5):
            cq = q[t]
            eff = sum(lam_total[j] / 5 * Ec * xb.iloc[t - l, j] for j in range(2) for l in range(5))
            gm = 100 - cost_share[i] + 0.5 * (cq.quarter == 4) + 0.02 * t + eff + rng.normal(0, 0.8) + ue * np.sin(t)
            rows.append({"unit_id": f"U{i}", "period_end": cq.end_time.date().isoformat(), "calendar_quarter": str(cq),
                         "gross_margin": gm})
    panel = pd.DataFrame(rows)
    # pre-sample: first 4 quarters set the exposure exactly to the true cost share
    first = panel.groupby("unit_id").head(4).index
    panel.loc[first, "gross_margin"] = 100 - np.repeat(cost_share, 4)
    return panel, xb


def test_quarterly_xbar_uses_quarter_averages():
    per = pd.date_range("2020-01-01", periods=9, freq="MS")
    lev = np.array([100, 100, 100, 110, 110, 110, 121, 121, np.nan])
    d = pd.DataFrame({"period": per, "c": 100 * np.log(lev)})
    x = firm.quarterly_xbar(d, ["c"])
    assert np.isclose(x.loc["2020Q2", "c"], 100 * np.log(1.1))
    assert np.isnan(x.loc["2020Q3", "c"])          # incomplete quarter stays missing


def test_recovers_known_lambda_and_zero():
    panel, xb = sim()
    spec = firm.FirmSpec(name="sim", drivers=["a", "b"])
    y, X, u, t, tg, E = firm.design(panel, xb, spec)
    r = firm.estimate(y, X, u, t, tg).set_index("driver")
    assert abs(r.loc["a", "Lambda"] + 0.30) < 0.03
    assert abs(r.loc["b", "Lambda"]) < 0.03
    assert len(E) == 9 and np.isclose(E.max() - E.min(), 35)


def test_wcr_and_permutation_reject_true_effect_not_null():
    panel, xb = sim(lam_total=(-0.30, 0.0), cluster_shock=0.5, seed=3)
    spec = firm.FirmSpec(name="sim", drivers=["a", "b"])
    y, X, u, t, tg, _ = firm.design(panel, xb, spec)
    pf = firm.permutation_fn(panel, xb, spec)
    r = firm.estimate(y, X, u, t, tg, boot=999, perm_fn=pf, perm=199).set_index("driver")
    assert r.loc["a", "p_wcr"] < 0.02 and r.loc["a", "p_perm"] < 0.05
    assert r.loc["b", "p_wcr"] > 0.05


def test_wcr_size_roughly_right_under_null():
    rej = 0
    for s in range(30):
        panel, xb = sim(lam_total=(0.0, 0.0), cluster_shock=0.6, seed=100 + s)
        spec = firm.FirmSpec(name="sim", drivers=["a"])
        y, X, u, t, tg, _ = firm.design(panel, xb, spec)
        rej += firm.estimate(y, X, u, t, tg, boot=199, seed=s).p_wcr.iloc[0] < 0.10
    assert rej <= 7                                   # nominal 10% of 30 = 3; generous band


def test_drop_first_and_exclusions():
    panel, xb = sim(units=4, T=20)
    panel["flag"] = False
    panel.loc[panel.unit_id == "U0", "flag"] = True
    spec = firm.FirmSpec(name="sim", drivers=["a"], exclude_rows="flag", exclude_units=["U3"])
    y, X, u, t, tg, E = firm.design(panel, xb, spec)
    assert len(y) == 2 * (20 - 4)                     # U1, U2 only, first 4 quarters dropped
    assert list(E.index) == ["U0", "U1", "U2"]       # exposure still computed before row exclusion
