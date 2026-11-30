"""Instability checks from analysis plan section 7, items (v) and (vi).

(v)  sup-Wald test for one unknown break in the h = 12 sign-split coefficients
     (Andrews 1993), 15% trimming. Partial break: only the tested coefficients
     (b+ and b- of the named drivers) may shift; every other coefficient is held
     fixed. Variance: HC1, as for the pointwise results; Newey-West with
     bandwidth h + 1 as a check. p-values come from the asymptotic null
     distribution, simulated here from Brownian motion (no table lookup).
(vi) rolling 15-year windows, descriptive only: no test is run on them.
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd

from . import lp


# ---------------------------------------------------------------- asymptotic null
_NULL_CACHE: dict[tuple[int, float, int, int], np.ndarray] = {}


def sup_wald_null(p: int, trim: float = 0.15, sims: int = 20_000, grid: int = 5_000,
                  seed: int = 20261130) -> np.ndarray:
    """Draws of sup_{l in [trim, 1-trim]} |B(l) - l B(1)|^2 / (l (1 - l)), B a p-dim Brownian motion."""
    key = (p, trim, sims, grid)
    if key in _NULL_CACHE:
        return _NULL_CACHE[key]
    rng = np.random.default_rng(seed + p)
    lam = np.arange(1, grid + 1) / grid
    keep = (lam >= trim) & (lam <= 1 - trim)
    out = np.empty(sims)
    chunk = 1_000
    for i in range(0, sims, chunk):
        m = min(chunk, sims - i)
        B = np.cumsum(rng.standard_normal((m, grid, p)), axis=1) / np.sqrt(grid)
        bridge = B - lam[None, :, None] * B[:, -1:, :]
        stat = (bridge ** 2).sum(axis=2)[:, keep] / (lam[keep] * (1 - lam[keep]))[None, :]
        out[i:i + m] = stat.max(axis=1)
    _NULL_CACHE[key] = out
    return out


def asy_pvalue(stat: float, p: int, trim: float = 0.15) -> float:
    null = sup_wald_null(p, trim)
    return float((null >= stat).mean())


# ---------------------------------------------------------------- the test
def _sup_path(My: np.ndarray, MZ: np.ndarray, Zraw: np.ndarray, M: np.ndarray, lo: int, hi: int,
              dof: float, nw_bw: int | None) -> np.ndarray:
    """Wald path via Frisch-Waugh: the break regressors Z*D are partialled on X once per date.

    For a subset of coefficients the HC (or NW) sandwich from the full regression equals the
    sandwich from the partialled regression, so this matches running the augmented OLS.
    """
    n = len(My)
    path = np.full(n, np.nan)
    for j in range(lo, hi + 1):
        ZD = Zraw.copy()
        ZD[:j] = 0.0
        W = M @ ZD
        WtW_inv = np.linalg.pinv(W.T @ W)
        b = WtW_inv @ (W.T @ My)
        u = My - W @ b
        S = W * u[:, None]
        meat = S.T @ S
        if nw_bw:
            for l in range(1, nw_bw + 1):
                G = S[l:].T @ S[:-l]
                meat += (1 - l / (nw_bw + 1)) * (G + G.T)
        V = WtW_inv @ meat @ WtW_inv * dof
        path[j] = float(b @ np.linalg.pinv(V) @ b)
    return path


def sup_wald_xy(y: np.ndarray, X: np.ndarray, tested: list[int], trim: float = 0.15,
                nw_bw: int | None = None, boot: int = 0, block: int = 24, seed: int = 20261130) -> dict:
    """sup-Wald over break positions j in [trim n, (1 - trim) n]; rows are in time order.

    Returns the statistic path, the sup, the argmax position, the asymptotic p-value and, if
    boot > 0, a fixed-design moving-block residual bootstrap p-value under the no-break null.
    """
    n, k = X.shape
    lo, hi = int(np.floor(trim * n)), min(int(np.ceil((1 - trim) * n)), n - 1)
    XtX_inv = np.linalg.pinv(X.T @ X)
    M = np.eye(n) - X @ XtX_inv @ X.T
    Zraw = X[:, tested]
    dof = n / (n - k - len(tested))
    path = _sup_path(M @ y, None, Zraw, M, lo, hi, dof, nw_bw)
    jstar = int(np.nanargmax(path))
    stat = float(np.nanmax(path))
    out = {"stat": stat, "argmax": jstar, "path": path, "p_asy": asy_pvalue(stat, len(tested), trim),
           "first_candidate": lo, "last_candidate": hi}
    if boot:
        rng = np.random.default_rng(seed)
        b = XtX_inv @ X.T @ y
        u = y - X @ b
        draws = np.empty(boot)
        for i in range(boot):
            starts = rng.integers(0, n - block + 1, size=n // block + 1)
            idx = np.concatenate([np.arange(s0, s0 + block) for s0 in starts])[:n]
            draws[i] = np.nanmax(_sup_path(M @ (X @ b + u[idx]), None, Zraw, M, lo, hi, dof, nw_bw))
        out |= {"p_boot": float((1 + (draws >= stat).sum()) / (boot + 1)),
                "crit_boot_5pct": float(np.quantile(draws, 0.95)), "boot_draws": boot}
    return out


def sup_wald(df: pd.DataFrame, spec: lp.LPSpec, drivers: list[str], h: int = 12,
             trim: float = 0.15, nw: bool = False, boot: int = 0, block: int = 24) -> dict:
    y, X = lp.design(df, spec, h)
    cols = list(X.columns)
    tested = [cols.index(f"{s}_{c}") for c in drivers for s in ("pos", "neg")]
    r = sup_wald_xy(y.to_numpy(float), X.to_numpy(float), tested, trim, nw_bw=(h + 1) if nw else None,
                    boot=boot, block=block)
    dates = X.index
    Xv = X.to_numpy(float)
    j = r["argmax"]
    # how much sign variation each tested regressor has on each side of the estimated break
    support = {cols[t]: {"nonzero_before": int((Xv[:j, t] != 0).sum()), "nonzero_after": int((Xv[j:, t] != 0).sum())}
               for t in tested}
    return {"spec": spec.name, "drivers": drivers, "h": h, "variance": "NW(h+1)" if nw else "HC1",
            "n": len(y), "k": X.shape[1], "restrictions": len(tested), "trim": trim,
            "sup_wald": r["stat"], "p_asymptotic": r["p_asy"],
            "p_boot": r.get("p_boot"), "crit_boot_5pct": r.get("crit_boot_5pct"),
            "break_date": str(dates[j].date()),
            "candidate_range": [str(dates[r["first_candidate"]].date()), str(dates[r["last_candidate"]].date())],
            "support_at_break": support,
            "path": pd.Series(r["path"], index=dates).dropna()}


# ---------------------------------------------------------------- rolling windows
def rolling(df: pd.DataFrame, spec: lp.LPSpec, h: int = 12, years: int = 15, step: int = 1) -> pd.DataFrame:
    """Re-estimate the horizon-h regression in windows of `years` x 12 months of outcome dates.

    A window [s, e] keeps months t with t >= s and t + h <= e, the same rule `design` uses
    for `start` and `end`. Descriptive only.
    """
    y_all, X_all = lp.design(df, replace(spec, end=None), h)
    first = max(X_all.index.min(), pd.Timestamp(spec.start) if spec.start else X_all.index.min())
    last_outcome = X_all.index.max() + pd.DateOffset(months=h)
    rows = []
    s = first
    while True:
        e = s + pd.DateOffset(months=12 * years - 1)
        if e > last_outcome:
            break
        sp = replace(spec, start=str(s.date()), end=str(e.date()))
        y, X = lp.design(df, sp, h)
        if len(y) > X.shape[1] + 5:
            b, u, A = lp._ols(y.to_numpy(float), X.to_numpy(float))
            V = lp._hc1(X.to_numpy(float), u, A)
            idx = {c: i for i, c in enumerate(X.columns)}
            for c in spec.drivers:
                ip, im = idx[f"pos_{c}"], idx[f"neg_{c}"]
                Xp, Xm = X.iloc[:, ip].to_numpy(), X.iloc[:, im].to_numpy()
                rows.append({"spec": spec.name, "driver": c, "h": h, "window_start": str(s.date()),
                             "window_end": str(e.date()), "n": len(y), "k": X.shape[1],
                             "rises": int((Xp > 0).sum()), "falls": int((Xm < 0).sum()),
                             "b_pos": b[ip], "se_pos": np.sqrt(V[ip, ip]),
                             "b_neg": b[im], "se_neg": np.sqrt(V[im, im]),
                             "theta": b[ip] - b[im],
                             "se_theta": np.sqrt(V[ip, ip] + V[im, im] - 2 * V[ip, im])})
        s = s + pd.DateOffset(months=step)
    return pd.DataFrame(rows)
