"""Audit checks added on 2026-12-01 (docs/deviations.md). Two kinds, kept apart:

1. SIMULATED VALIDATION (not empirical evidence): coverage of 95% HC1 intervals when the real
   regressors are held fixed and outcomes are simulated with a known oil elasticity and overlapping
   12-month errors, for the primary 12-lag model and a 3-lag model.
2. POST-ESTIMATION ROBUSTNESS INVESTIGATION (empirical, exploratory): parsimonious lag lengths.
   Not used to choose results.

Usage, from pipelines/:   python -m fizz.estimate.run_audit
Writes research/outputs/audit/.
"""
from __future__ import annotations

import json
from dataclasses import replace
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from . import lp
from .run import GOLD, OUT, PRIMARY, S1_START, S2_START

OUTA = OUT / "audit"
REPS, SEED, TRUE_B = 2_000, 20261201, 0.10


def coverage(df: pd.DataFrame) -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    rows = []
    for L in (12, 3):
        spec = replace(PRIMARY["S1"], start=S1_START, L=L)
        y, X = lp.design(df, spec, 12)
        Xv = X.to_numpy(float)
        n, k = Xv.shape
        cols = list(X.columns)
        ip, im = cols.index("pos_c_oil"), cols.index("neg_c_oil")
        _, u, _ = lp._ols(y.to_numpy(float), Xv)
        sig = u.std() / np.sqrt(13)                       # 13 overlapping monthly errors per outcome
        beta = np.zeros(k)
        beta[ip] = beta[im] = TRUE_B                      # symmetric truth: theta = 0
        hit_b = hit_t = hit_nw = 0
        est = []
        for _ in range(REPS):
            e = rng.normal(0, sig, n + 12)
            yy = Xv @ beta + np.convolve(e, np.ones(13), "valid")[:n]
            b, r, A = lp._ols(yy, Xv)
            V, Vn = lp._hc1(Xv, r, A), lp._nw(Xv, r, A, 13)
            th, se_t = b[ip] - b[im], np.sqrt(V[ip, ip] + V[im, im] - 2 * V[ip, im])
            hit_b += abs(b[ip] - TRUE_B) <= 1.96 * np.sqrt(V[ip, ip])
            hit_t += abs(th) <= 1.96 * se_t
            hit_nw += abs(b[ip] - TRUE_B) <= 1.96 * np.sqrt(Vn[ip, ip])
            est.append(b[ip])
        rows.append({"lags": L, "n": n, "k": k, "reps": REPS, "true_b_pos": TRUE_B, "coverage_hc1_b_pos": hit_b / REPS,
                     "coverage_hc1_theta": hit_t / REPS, "coverage_nw13_b_pos": hit_nw / REPS,
                     "mean_b_pos": float(np.mean(est)), "sd_b_pos": float(np.std(est))})
    return pd.DataFrame(rows)


def parsimonious(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for name, spec in [("S1_L12_primary", replace(PRIMARY["S1"], start=S1_START)),
                       ("S1_L3", replace(PRIMARY["S1"], start=S1_START, L=3)),
                       ("S1_L1", replace(PRIMARY["S1"], start=S1_START, L=1)),
                       ("S1_oil_only_L3", replace(PRIMARY["S1"], start=S1_START, L=3, drivers=["c_oil"])),
                       ("S2_L12_primary", replace(PRIMARY["S2"], start=S2_START)),
                       ("S2_L3", replace(PRIMARY["S2"], start=S2_START, L=3))]:
        y, X = lp.design(df, spec, 12)
        b, u, A = lp._ols(y.to_numpy(float), X.to_numpy(float))
        V = lp._hc1(X.to_numpy(float), u, A)
        c = {k: i for i, k in enumerate(X.columns)}
        for d in spec.drivers:
            ip, im = c[f"pos_{d}"], c[f"neg_{d}"]
            rows.append({"spec": name, "driver": d, "h": 12, "n": len(y), "k": X.shape[1],
                         "b_pos": b[ip], "se_pos": np.sqrt(V[ip, ip]), "theta": b[ip] - b[im],
                         "se_theta": np.sqrt(V[ip, ip] + V[im, im] - 2 * V[ip, im])})
    return pd.DataFrame(rows)


def main() -> None:
    OUTA.mkdir(parents=True, exist_ok=True)
    df = pd.read_parquet(GOLD)
    cov, par = coverage(df), parsimonious(df)
    cov.to_csv(OUTA / "coverage_simulation.csv", index=False)
    par.to_csv(OUTA / "parsimonious_h12.csv", index=False)
    (OUTA / "run_meta.json").write_text(json.dumps({
        "run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "seed": SEED, "reps": REPS,
        "labels": {"coverage_simulation.csv": "Simulated validation (not empirical evidence)",
                   "parsimonious_h12.csv": "Post-estimation robustness investigation (exploratory)"}}, indent=1), encoding="utf-8")
    print(cov.round(3).to_string(index=False))
    print(par.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
