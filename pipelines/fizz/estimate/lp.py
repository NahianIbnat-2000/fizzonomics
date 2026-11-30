"""Local projections with sign-split regressors (analysis plan sections 3 and 4).

    y_{t+h} - y_{t-1} = a_h + sum_k (b+_{k,h} x+_{k,t} + b-_{k,h} x-_{k,t})
                        + sum_{l=1..L} [ r dy_{t-l} + sum_k (p+ x+_{k,t-l} + p- x-_{k,t-l}) + d' dz_{t-l} ]
                        + month dummies + e

Sign convention: x+ = max(x,0) >= 0, x- = min(x,0) <= 0. Symmetry: b+ = b-.
theta = b+ - b-.

Inference:
- pointwise: HC1 on the lag-augmented regression (Montiel Olea & Plagborg-Moller 2021);
  robustness: Newey-West with bandwidth h+1.
- simultaneous band over h = 0..H: horizon-stacked influence functions, Newey-West
  long-run covariance with bandwidth `band_bw` (plan: 25), sup-t critical value simulated
  from the implied correlation matrix (Montiel Olea & Plagborg-Moller 2019).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd


@dataclass
class LPSpec:
    name: str
    y: str                       # level column, e.g. "y_ppi" (100 ln)
    drivers: list[str]           # level columns of drivers, e.g. ["c_hfcs42", ...]
    controls: list[str] = field(default_factory=lambda: ["z_core_cpi"])
    H: int = 24
    L: int = 12
    start: str | None = None     # first month whose outcome change and regressors all exist (see deviations)
    end: str | None = None
    drop: str | None = None      # boolean column; rows where True are dropped
    interact: str | None = None  # boolean column; adds x+ * D and x- * D at t (instability check)
    deflate_by: str | None = None  # level column subtracted from y and every driver (relative prices)
    month_dummies: bool = True


def _prep(df: pd.DataFrame, spec: LPSpec) -> pd.DataFrame:
    d = df.set_index("period").sort_index().copy()
    cols = [spec.y] + spec.drivers + spec.controls
    lv = d[cols].copy()
    if spec.deflate_by:
        for c in [spec.y] + spec.drivers:
            lv[c] = lv[c] - d[spec.deflate_by]
    out = pd.DataFrame(index=d.index)
    out["y"] = lv[spec.y]
    dy = lv[spec.y].diff()
    out["dy"] = dy
    for c in spec.drivers:
        dc = lv[c].diff()
        out[f"pos_{c}"] = dc.clip(lower=0)
        out[f"neg_{c}"] = dc.clip(upper=0)
    for c in spec.controls:
        out[f"dz_{c}"] = lv[c].diff()
    out["month"] = d.index.month
    for col in ("covid_window", "inflation_2021_23"):
        if col in d:
            out[col] = d[col].astype(bool)
    return out


def design(df: pd.DataFrame, spec: LPSpec, h: int) -> tuple[pd.Series, pd.DataFrame]:
    """Left-hand side and regressors for horizon h. Rows with any missing value are dropped."""
    p = _prep(df, spec)
    cols = {"const": pd.Series(1.0, index=p.index)}
    shock_cols = []
    for c in spec.drivers:
        for s in ("pos", "neg"):
            cols[f"{s}_{c}"] = p[f"{s}_{c}"]
            shock_cols.append(f"{s}_{c}")
    if spec.interact:
        D = p[spec.interact].astype(float)
        for col in list(shock_cols):
            cols[f"{col}_x_{spec.interact}"] = cols[col] * D
        cols[f"D_{spec.interact}"] = D
    for l in range(1, spec.L + 1):
        cols[f"dy_l{l}"] = p["dy"].shift(l)
        for col in shock_cols:
            cols[f"{col}_l{l}"] = p[col].shift(l)
        for c in spec.controls:
            cols[f"dz_{c}_l{l}"] = p[f"dz_{c}"].shift(l)
    if spec.month_dummies:
        for m in range(2, 13):
            cols[f"m{m}"] = (p["month"] == m).astype(float)
    X = pd.DataFrame(cols, index=p.index)
    yh = p["y"].shift(-h) - p["y"].shift(1)
    keep = yh.notna() & X.notna().all(axis=1)
    if spec.start:
        keep &= X.index >= pd.Timestamp(spec.start)
    if spec.end:   # last month whose outcome (t+h) is inside the sample
        keep &= (X.index + pd.DateOffset(months=h)) <= pd.Timestamp(spec.end)
    if spec.drop:
        keep &= ~p[spec.drop].reindex(X.index).fillna(False).astype(bool)
    return yh[keep], X[keep]


def _ols(y: np.ndarray, X: np.ndarray):
    XtX_inv = np.linalg.pinv(X.T @ X)
    b = XtX_inv @ X.T @ y
    u = y - X @ b
    return b, u, XtX_inv


def _hc1(X, u, XtX_inv):
    n, k = X.shape
    meat = (X * u[:, None]).T @ (X * u[:, None])
    return XtX_inv @ meat @ XtX_inv * n / (n - k)


def _nw(X, u, XtX_inv, bw):
    n, k = X.shape
    S = X * u[:, None]
    meat = S.T @ S
    for l in range(1, bw + 1):
        w = 1 - l / (bw + 1)
        G = S[l:].T @ S[:-l]
        meat += w * (G + G.T)
    return XtX_inv @ meat @ XtX_inv * n / (n - k)


def estimate(df: pd.DataFrame, spec: LPSpec, band_bw: int = 25, sims: int = 100_000, seed: int = 20261130) -> dict:
    """Run every horizon. Returns a tidy frame plus joint-inference objects."""
    rows, infl = [], {}
    targets = []
    for c in spec.drivers:
        targets += [f"pos_{c}", f"neg_{c}"]
    if spec.interact:
        targets += [f"{t}_x_{spec.interact}" for t in list(targets)]
    for h in range(spec.H + 1):
        yh, X = design(df, spec, h)
        if len(yh) <= X.shape[1] + 5:
            continue
        b, u, A = _ols(yh.to_numpy(float), X.to_numpy(float))
        V = _hc1(X.to_numpy(float), u, A)
        Vnw = _nw(X.to_numpy(float), u, A, h + 1)
        idx = {c: i for i, c in enumerate(X.columns)}
        n, k = X.shape
        # influence functions for joint inference, indexed by month t. Scaled by sqrt(n/(n-k)) so that
        # the stacked covariance with bandwidth 0 reproduces the pointwise HC1 variances exactly
        # (deviation of 2026-12-01: before, joint inference used HC0 scale).
        psi = (X.to_numpy(float) @ A) * u[:, None] * np.sqrt(n / (n - k))
        for t in targets:
            infl[(t, h)] = pd.Series(psi[:, idx[t]], index=X.index)
        for c in spec.drivers:
            ip, im = idx[f"pos_{c}"], idx[f"neg_{c}"]
            th = b[ip] - b[im]
            vth = V[ip, ip] + V[im, im] - 2 * V[ip, im]
            vth_nw = Vnw[ip, ip] + Vnw[im, im] - 2 * Vnw[ip, im]
            infl[(f"theta_{c}", h)] = infl[(f"pos_{c}", h)] - infl[(f"neg_{c}", h)]
            rows.append({"spec": spec.name, "driver": c, "h": h, "n": n, "k": k,
                         "start_used": str(X.index.min().date()), "end_used": str(X.index.max().date()),
                         "b_pos": b[ip], "se_pos": np.sqrt(V[ip, ip]), "se_pos_nw": np.sqrt(Vnw[ip, ip]),
                         "b_neg": b[im], "se_neg": np.sqrt(V[im, im]), "se_neg_nw": np.sqrt(Vnw[im, im]),
                         "theta": th, "se_theta": np.sqrt(vth), "se_theta_nw": np.sqrt(vth_nw)})
            if spec.interact:
                jp, jm = idx[f"pos_{c}_x_{spec.interact}"], idx[f"neg_{c}_x_{spec.interact}"]
                Vsub = V[np.ix_([jp, jm], [jp, jm])]
                bsub = b[[jp, jm]]
                wald = float(bsub @ np.linalg.pinv(Vsub) @ bsub)
                rows[-1] |= {"b_pos_x": b[jp], "se_pos_x": np.sqrt(V[jp, jp]),
                             "b_neg_x": b[jm], "se_neg_x": np.sqrt(V[jm, jm]), "wald_interaction_2df": wald}
    res = pd.DataFrame(rows)
    out = {"table": res, "bands": {}}
    rng = np.random.default_rng(seed)
    for c in spec.drivers:
        for key in ("pos", "neg", "theta"):
            name = f"{key}_{c}"
            band = joint_band(infl, name, spec.H, band_bw, rng, sims)
            if band is not None:
                out["bands"][name] = band
    out["influence"] = infl
    return out


def stacked_cov(infl: dict, name: str, hs: list[int], bw: int) -> tuple[np.ndarray, list[int]]:
    """Newey-West long-run covariance of the horizon-stacked influence functions."""
    cols = [infl[(name, h)].rename(h) for h in hs if (name, h) in infl]
    if not cols:
        return np.empty((0, 0)), []
    Psi = pd.concat(cols, axis=1).fillna(0.0)    # month without horizon-h observation contributes 0
    P = Psi.to_numpy()
    Om = P.T @ P
    for l in range(1, bw + 1):
        w = 1 - l / (bw + 1)
        G = P[l:].T @ P[:-l]
        Om += w * (G + G.T)
    return Om, list(Psi.columns)


def joint_band(infl, name, H, bw, rng, sims) -> dict | None:
    Om, hs = stacked_cov(infl, name, list(range(H + 1)), bw)
    if not hs:
        return None
    se = np.sqrt(np.diag(Om))
    corr = Om / np.outer(se, se)
    w, v = np.linalg.eigh((corr + corr.T) / 2)
    Lc = v @ np.diag(np.sqrt(np.clip(w, 0, None)))
    Z = rng.standard_normal((sims, len(hs))) @ Lc.T
    crit = float(np.quantile(np.abs(Z).max(axis=1), 0.95))
    return {"h": hs, "se_joint": se.tolist(), "crit_sup_t_95": crit}


def joint_wald(infl: dict, name: str, hs: list[int], est: np.ndarray, bw: int = 25) -> tuple[float, int]:
    """Wald statistic for est_h = 0 for all h in hs, using the stacked long-run covariance."""
    Om, used = stacked_cov(infl, name, hs, bw)
    e = np.asarray([est[hs.index(h)] for h in used])
    W = float(e @ np.linalg.pinv(Om) @ e)
    return W, len(used)
