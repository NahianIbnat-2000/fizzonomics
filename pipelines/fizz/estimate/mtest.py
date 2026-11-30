"""Romano-Wolf stepdown (Romano & Wolf 2005) with a moving-block bootstrap, plus Holm.

The bootstrap resamples blocks of calendar months (block length 24, plan section 6).
The same month blocks are used for every regression in a draw, so the dependence
between stage 1 and stage 2 statistics is preserved. Statistics are studentized
with HC1 standard errors computed in each draw.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from .lp import _hc1, _ols


def holm(p: np.ndarray) -> np.ndarray:
    order = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * p[i]))
        adj[i] = running
    return adj


def romano_wolf(datasets: list[tuple[pd.Series, pd.DataFrame, list[tuple[str, str]]]],
                draws: int = 2000, block: int = 24, seed: int = 20261130, return_draws: bool = False):
    """datasets: list of (y, X, tests); each test is (test_id, linear combination 'colA' or 'colA-colB').

    Returns one row per test: estimate, se, t, raw p (normal), Holm p, Romano-Wolf p.
    """
    def stat(y, X, combo):
        b, u, A = _ols(y, X)
        V = _hc1(X, u, A)
        return b, V

    def lin(cols, combo):
        w = np.zeros(len(cols))
        if "-" in combo:
            a, c = combo.split("-")
            w[cols.index(a)], w[cols.index(c)] = 1, -1
        else:
            w[cols.index(combo)] = 1
        return w

    ids, est, se = [], [], []
    for y, X, tests in datasets:
        b, V = stat(y.to_numpy(float), X.to_numpy(float), None)
        cols = list(X.columns)
        for tid, combo in tests:
            w = lin(cols, combo)
            ids.append(tid)
            est.append(w @ b)
            se.append(np.sqrt(w @ V @ w))
    est, se = np.array(est), np.array(se)
    tstat = est / se
    p_raw = 2 * (1 - stats.norm.cdf(np.abs(tstat)))

    months = sorted(set().union(*[set(X.index) for _, X, _ in datasets]))
    months = pd.DatetimeIndex(months)
    T = len(months)
    nblocks = int(np.ceil(T / block))
    rng = np.random.default_rng(seed)
    tb = np.empty((draws, len(ids)))
    pos_maps = [pd.Series(np.arange(len(X)), index=X.index) for _, X, _ in datasets]
    for d in range(draws):
        starts = rng.integers(0, T - block + 1, nblocks)
        sel = np.concatenate([np.arange(s, s + block) for s in starts])[:T]
        chosen = months[sel]
        j = 0
        for (y, X, tests), pm in zip(datasets, pos_maps):
            rows = pm.reindex(chosen).dropna().astype(int).to_numpy()
            yy, XX = y.to_numpy(float)[rows], X.to_numpy(float)[rows]
            b, u, A = _ols(yy, XX)
            V = _hc1(XX, u, A)
            cols = list(X.columns)
            for tid, combo in tests:
                w = lin(cols, combo)
                tb[d, j] = (w @ b - est[j]) / np.sqrt(w @ V @ w)   # centred at the sample estimate
                j += 1

    # stepdown
    order = np.argsort(-np.abs(tstat))
    p_rw = np.empty(len(ids))
    running = 0.0
    remaining = list(order)
    for i in order:
        maxstat = np.abs(tb[:, remaining]).max(axis=1)
        p = float((maxstat >= abs(tstat[i])).mean())
        running = max(running, p)
        p_rw[i] = running
        remaining.remove(i)
    p_boot = (np.abs(tb) >= np.abs(tstat)[None, :]).mean(axis=0)   # single-test bootstrap p
    out = pd.DataFrame({"test": ids, "estimate": est, "se_hc1": se, "t": tstat,
                        "p_raw": p_raw, "p_boot_single": p_boot, "p_holm": holm(p_raw), "p_romano_wolf": p_rw})
    # return_draws (added 2026-12-01, default off): also return the centred bootstrap t-statistics, draws x tests,
    # so that power and precision can be computed from the same resampling scheme. Results are unchanged.
    return (out, tb) if return_draws else out
