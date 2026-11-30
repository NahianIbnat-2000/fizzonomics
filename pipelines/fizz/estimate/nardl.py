"""Nonlinear ARDL cross-check (analysis plan section 5), via statsmodels UECM.

Partial sums use the same sign convention as the local projections:
C+_t = sum_{s<=t} max(dx_s, 0), C-_t = sum_{s<=t} min(dx_s, 0), started at the sample start.
Long-run multipliers L+ = -v+/rho, L- = -v-/rho (delta-method standard errors).
Long-run results are interpreted only if the Pesaran-Shin-Smith (2001) bounds test
(case 3: unrestricted intercept, no trend) rejects "no levels relationship".
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from statsmodels.tsa.ardl import UECM
from statsmodels.tsa.stattools import adfuller, kpss


def partial_sums(df: pd.DataFrame, cols: list[str], start: str | None) -> pd.DataFrame:
    d = df.set_index("period").sort_index()
    if start:
        d = d[d.index >= pd.Timestamp(start)]
    out = pd.DataFrame(index=d.index)
    for c in cols:
        dx = d[c].diff()
        out[f"{c}_P"] = dx.clip(lower=0).fillna(0).cumsum()
        out[f"{c}_N"] = dx.clip(upper=0).fillna(0).cumsum()
    return out


def longest_run(data: pd.DataFrame) -> pd.DataFrame:
    """Longest stretch of consecutive months with no missing value (ARDL needs no gaps)."""
    seg = data.index.to_series().diff().dt.days.gt(31).cumsum()
    best = seg.value_counts().idxmax()
    return data[seg == best].asfreq("MS")


def run(df: pd.DataFrame, y: str, drivers: list[str], start: str | None = None, maxlag: int = 12) -> dict:
    d = df.set_index("period").sort_index()
    ps = partial_sums(df, drivers, start)
    data = pd.concat([d[y], ps], axis=1).dropna()
    data = longest_run(data)
    endog, exog = data[y], data.drop(columns=[y])
    # AIC over p (lags of y) and one common q for all partial sums, both 1..maxlag, on a common
    # sample (hold_back = maxlag). The plan specifies "p, q by AIC up to 12".
    best = None
    for p_ in range(1, maxlag + 1):
        for q_ in range(1, maxlag + 1):
            r = UECM(endog, p_, exog, q_, trend="c", seasonal=True, hold_back=maxlag).fit()
            if best is None or r.aic < best[0]:
                best = (r.aic, p_, q_)
    _, lags, q = best
    order = {k: q for k in exog.columns}
    mod = UECM(endog, lags, exog, q, trend="c", seasonal=True)
    res = mod.fit()
    bt = res.bounds_test(case=3)
    names = list(res.params.index)
    V = res.cov_params()
    rho_name = f"{y}.L1"
    out = {"n": int(res.nobs), "start": str(data.index.min().date()), "end": str(data.index.max().date()),
           "ardl_lags_y": int(lags), "ardl_lags_x": {k: int(v) for k, v in order.items()},
           "rho": float(res.params[rho_name]),
           "bounds_F": float(bt.statistic),
           "bounds_crit": {str(k): [float(x) for x in v] for k, v in bt.critical_values.iterrows()},
           "bounds_p_I0": float(bt.pvalue["lower"]), "bounds_p_I1": float(bt.pvalue["upper"]),
           "drivers": {}}
    for c in drivers:
        res_c = {}
        for s in ("P", "N"):
            vname = f"{c}_{s}.L1"
            v, rho = res.params[vname], res.params[rho_name]
            L = -v / rho
            g = np.zeros(len(names))
            g[names.index(vname)] = -1 / rho
            g[names.index(rho_name)] = v / rho ** 2
            res_c[f"L_{s}"] = float(L)
            res_c[f"se_L_{s}"] = float(np.sqrt(g @ V.to_numpy() @ g))
        # long-run symmetry L+ = L-  <=>  v+ = v-
        lr = res.wald_test(f"{c}_P.L1 = {c}_N.L1", scalar=True)
        res_c["wald_longrun_sym_stat"], res_c["wald_longrun_sym_p"] = float(lr.statistic), float(lr.pvalue)
        # short-run additive symmetry: sum of D.C+ terms = sum of D.C- terms
        dp = [n for n in names if n.startswith(f"D.{c}_P")]
        dn = [n for n in names if n.startswith(f"D.{c}_N")]
        if dp and dn:
            sr = res.wald_test(" + ".join(dp) + " = " + " + ".join(dn), scalar=True)
            res_c["wald_shortrun_sym_stat"], res_c["wald_shortrun_sym_p"] = float(sr.statistic), float(sr.pvalue)
        out["drivers"][c] = res_c
    return out


def unit_roots(df: pd.DataFrame, cols: list[str], start: str | None = None) -> pd.DataFrame:
    d = df.set_index("period").sort_index()
    if start:
        d = d[d.index >= pd.Timestamp(start)]
    rows = []
    for c in cols:
        for form, s in (("level", d[c]), ("change", d[c].diff())):
            s = s.dropna()
            if len(s) < 50:
                continue
            adf_stat, adf_p, *_ = adfuller(s, autolag="AIC", regression="c")
            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                k_stat, k_p, *_ = kpss(s, regression="c", nlags="auto")
            rows.append({"series": c, "form": form, "n": len(s), "adf_stat": adf_stat, "adf_p": adf_p,
                         "kpss_stat": k_stat, "kpss_p_bounded": k_p})
    return pd.DataFrame(rows)
