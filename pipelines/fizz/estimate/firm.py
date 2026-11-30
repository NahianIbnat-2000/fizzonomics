"""Firm layer (analysis plan section 9; details fixed in docs/deviations.md).

    GM_iq = a_{i, quarter-of-year} + tau_q + sum_k sum_{l=0..4} lambda_kl * E_i * xbar_k,q-l + u_iq

GM: gross margin (%). tau_q: calendar-quarter effects, so only relative effects are
identified: how margins of high-exposure units move compared with low-exposure units.
E_i: exposure proxy, centred across units. xbar_k,q: % change in the quarterly average
price of commodity k. Estimand: Lambda_k = sum_l lambda_kl.

Inference: CR1 (by unit), Driscoll-Kraay (time = calendar quarter), wild cluster
restricted bootstrap with Webb 6-point weights, and permutation of exposure across units.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

WEBB = np.array([-np.sqrt(1.5), -1.0, -np.sqrt(0.5), np.sqrt(0.5), 1.0, np.sqrt(1.5)])


# ---------------------------------------------------------------- inputs
def quarterly_xbar(prices: pd.DataFrame, drivers: list[str]) -> pd.DataFrame:
    """100 x change in ln of the calendar-quarter average price. Gold levels are 100 ln(P).

    A quarter needs all three months; otherwise it and the next change are missing.
    """
    d = prices.set_index("period")[drivers].copy()
    lev = np.exp(d / 100.0)
    q = lev.index.to_period("Q")
    g = lev.groupby(q)
    avg = g.mean().where(g.count() == 3)
    out = 100 * np.log(avg).diff()
    out.index = out.index.astype(str)
    return out


def exposure_cost_share(panel: pd.DataFrame, first_n: int = 4) -> pd.Series:
    """Pre-sample cost-of-sales share (%) = mean of 100 - gross margin over each unit's first `first_n` quarters."""
    p = panel.sort_values(["unit_id", "period_end"])
    return p.groupby("unit_id").head(first_n).groupby("unit_id")["gross_margin"].apply(lambda s: 100 - s.mean())


@dataclass
class FirmSpec:
    name: str
    drivers: list[str]
    L: int = 4
    drop_first: int = 4                 # pre-sample quarters per unit, used for exposure and then dropped
    exclude_units: list[str] = field(default_factory=list)
    exclude_rows: str | None = None     # boolean column in the panel; True rows dropped (e.g. ko_refranchising)
    scale: float = 10.0                 # exposure unit: 10 percentage points


def design(panel: pd.DataFrame, xbar: pd.DataFrame, spec: FirmSpec, exposure: pd.Series | None = None):
    """Returns y, X (DataFrame), unit codes, time codes, target column names {k: [cols]}, exposure used."""
    p = panel[~panel.unit_id.isin(spec.exclude_units)].sort_values(["unit_id", "period_end"]).copy()
    E = exposure if exposure is not None else exposure_cost_share(p, spec.drop_first)
    E = E[E.index.isin(p.unit_id.unique())]
    p["_rank"] = p.groupby("unit_id").cumcount()
    p = p[p._rank >= spec.drop_first]
    if spec.exclude_rows:
        p = p[~p[spec.exclude_rows].astype(bool)]
    Ec = (E - E.mean()) / spec.scale
    cq = pd.PeriodIndex(p.calendar_quarter, freq="Q")
    cols, targets = {}, {}
    for k in spec.drivers:
        targets[k] = []
        for l in range(spec.L + 1):
            lagged = xbar[k].reindex((cq - l).astype(str)).to_numpy()
            name = f"E_x_{k}_l{l}"
            cols[name] = p.unit_id.map(Ec).to_numpy() * lagged
            targets[k].append(name)
    W = pd.DataFrame(cols, index=p.index)
    qoy = cq.quarter.astype(str)
    fe1 = pd.get_dummies(p.unit_id.astype(str) + "_q" + qoy, dtype=float)
    fe2 = pd.get_dummies(pd.Series(cq.astype(str), index=p.index), dtype=float).iloc[:, 1:]
    X = pd.concat([W, fe1.set_axis(p.index), fe2], axis=1)
    keep = X.notna().all(axis=1) & p.gross_margin.notna()
    X, p = X[keep], p[keep]
    units = pd.Categorical(p.unit_id).codes
    times = pd.PeriodIndex(p.calendar_quarter, freq="Q")
    return p.gross_margin.to_numpy(float), X, units, times, targets, E


# ---------------------------------------------------------------- estimation
def _fit(y, X):
    A = np.linalg.pinv(X.T @ X) @ X.T
    b = A @ y
    return b, y - X @ b, A


def _cr1_var(a: np.ndarray, u: np.ndarray, units: np.ndarray, k: int) -> np.ndarray:
    """Variance of a'y for each column of u (n x B), clustered by unit, CR1 scaling."""
    n = len(units)
    G = units.max() + 1
    S = np.zeros((G,) + u.shape[1:])
    np.add.at(S, units, a.reshape((-1,) + (1,) * (u.ndim - 1)) * u)
    c = G / (G - 1) * (n - 1) / (n - k)
    return c * (S ** 2).sum(axis=0)


def _dk_var(a, u, times: pd.PeriodIndex, bw: int) -> float:
    t0 = times.min()
    idx = np.asarray([(t - t0).n for t in times])
    s = np.zeros(idx.max() + 1)
    np.add.at(s, idx, a * u)
    v = float(s @ s)
    for l in range(1, bw + 1):
        v += 2 * (1 - l / (bw + 1)) * float(s[l:] @ s[:-l])
    return v


def estimate(y, X: pd.DataFrame, units, times, targets: dict, boot: int = 0, perm_fn=None, perm: int = 0,
             dk_bw: int = 3, seed: int = 20261130) -> pd.DataFrame:
    Xv = X.to_numpy(float)
    n, k = Xv.shape
    k_eff = np.linalg.matrix_rank(Xv)
    b, u, A = _fit(y, Xv)
    cols = list(X.columns)
    rng = np.random.default_rng(seed)
    rows = []
    for drv, names in targets.items():
        w = np.zeros(k)
        w[[cols.index(c) for c in names]] = 1.0
        a = w @ A
        lam = float(w @ b)
        se = float(np.sqrt(_cr1_var(a, u, units, k_eff)))
        se_dk = float(np.sqrt(_dk_var(a, u, times, dk_bw)))
        row = {"driver": drv, "Lambda": lam, "se_cr1": se, "t_cr1": lam / se, "se_dk": se_dk,
               "n": n, "units": int(units.max() + 1), "quarters": int(len(set(times)))}
        if boot:
            row |= wcr(y, Xv, A, w, units, k_eff, lam / se, boot, rng)
        if perm and perm_fn is not None:
            draws = np.array([perm_fn(drv, rng) for _ in range(perm)])
            # Permutations that reproduce the observed exposure pattern give the observed Lambda up to rounding; count
            # them as ties with a relative tolerance, so the p-value does not depend on platform floating-point noise.
            tol = 1e-9 * max(abs(lam), 1e-12)
            row |= {"p_perm": float((1 + (np.abs(draws) >= abs(lam) - tol).sum()) / (perm + 1)), "perm_draws": perm}
        rows.append(row)
    return pd.DataFrame(rows)


def wcr(y, Xv, A, w, units, k_eff, t_obs, draws, rng) -> dict:
    """Wild cluster restricted bootstrap of the CR1 t-statistic for w'b = 0 (Webb weights)."""
    XtX_inv = np.linalg.pinv(Xv.T @ Xv)
    b = A @ y
    b_r = b - XtX_inv @ w * (w @ b) / (w @ XtX_inv @ w)      # restricted LS under w'b = 0
    yr = Xv @ b_r
    ur = y - yr
    a = w @ A
    G = units.max() + 1
    V = WEBB[rng.integers(0, 6, size=(G, draws))]
    ustar_raw = ur[:, None] * V[units]                        # n x B
    num = a @ yr + a @ ustar_raw                              # w'b* (w'b_r = 0 so a @ yr ~ 0)
    resid = ustar_raw - Xv @ (A @ ustar_raw)                  # y* residuals: M (ur * v), since M yr = 0
    se = np.sqrt(_cr1_var(a, resid, units, k_eff))
    t = num / se
    return {"p_wcr": float((1 + (np.abs(t) >= abs(t_obs)).sum()) / (draws + 1)), "wcr_draws": draws}


def permutation_fn(panel, xbar, spec: FirmSpec, exposure: pd.Series | None = None):
    """Returns f(driver, rng) -> Lambda_k with the exposure values shuffled across units."""
    y, X, units, times, targets, E = design(panel, xbar, spec, exposure)
    base_cols = [c for c in X.columns if not c.startswith("E_x_")]
    # rebuild W from xbar with permuted exposure; rows are the same as in `design`
    _, Xw, _, _, _, _ = design(panel, xbar, spec, pd.Series(spec.scale, index=E.index) + E.mean())
    # with exposure equal to mean + scale for everyone, Ec = 1, so Xw's W columns are the raw lagged xbar
    raw = Xw[[c for c in X.columns if c.startswith("E_x_")]].to_numpy(float)
    unit_of_row = panel.loc[X.index, "unit_id"].to_numpy()
    names = list(E.index)
    Xfe = X[base_cols].to_numpy(float)
    wcols = [c for c in X.columns if c.startswith("E_x_")]

    def f(drv, rng):
        Ep = pd.Series(rng.permutation(E.to_numpy()), index=names)
        Ec = ((Ep - Ep.mean()) / spec.scale).reindex(unit_of_row).to_numpy()
        Xp = np.hstack([raw * Ec[:, None], Xfe])
        b, _, _ = _fit(y, Xp)
        idx = [wcols.index(c) for c in targets[drv]]
        return float(b[idx].sum())
    return f
