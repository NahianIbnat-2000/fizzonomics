"""What can the data rule out? Precision, power and equivalence for the eight pre-registered tests.

Added on 2026-12-01 after the primary results were known (docs/deviations.md). Nothing here changes a primary
test, its p-value or its verdict. It answers a different question: when a test is not significant, is that
because the effect is small, or because the data cannot tell? Three kinds of output, labelled in run_meta.json:

1. PRECISION OF THE PUBLISHED ESTIMATES (post-estimation, uses the actual data):
   bootstrap-t 90% and 95% intervals, the values each interval rules out, minimum detectable effects (MDE)
   at 80% power with and without the multiple-testing correction, equivalence bounds (TOST), and a test of
   complete proportional pass-through (elasticity = 1) for the producer-to-shelf link.
   All critical values come from the same moving-block bootstrap as the Romano-Wolf correction
   (mtest.romano_wolf, 2,000 draws, 24-month blocks, seed 20261130), so serial dependence and overlapping
   12-month horizons are built in.
2. DESCRIPTIVE / EXPLORATORY: expanding-sample estimates (how precision grows with sample length) and the
   share of months in which each sweetener and commodity price series changes.
3. SIMULATED VALIDATION (not empirical evidence): how a price series that changes only in some months
   (like the corn syrup list price) weakens an estimate, holding everything else equal.

No equivalence margin is chosen here. For each test the output gives the smallest margin that the data
could declare equivalent at the 5% level; a reader compares it with a margin justified on economic grounds.

Usage, from pipelines/:   python -m fizz.estimate.run_precision
Writes research/outputs/precision/.
"""
from __future__ import annotations

import json
from dataclasses import replace
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from . import lp, mtest
from .run import GOLD, H_TEST, OUT, PRIMARY, S1_DRIVERS, S1_START, S2_START

OUTP = OUT / "precision"
SEED_SIM = 20261202
POWER_TARGET = 0.80


def bootstrap_draws(df: pd.DataFrame):
    """Rebuild the eight primary tests exactly as fizz.estimate.run does and return the bootstrap t draws."""
    y1, X1 = lp.design(df, PRIMARY["S1"], H_TEST)
    y2, X2 = lp.design(df, PRIMARY["S2"], H_TEST)
    tests1 = [(f"P{i+1}_{c}", f"pos_{c}") for i, c in enumerate(S1_DRIVERS)] + \
             [(f"A{i+1}_{c}", f"pos_{c}-neg_{c}") for i, c in enumerate(S1_DRIVERS)]
    tests2 = [("S1_ppi_to_cpi", "pos_y_ppi"), ("S2_ppi_to_cpi_asym", "pos_y_ppi-neg_y_ppi")]
    prim, tb = mtest.romano_wolf([(y1, X1, tests1), (y2, X2, tests2)], draws=2000, block=24, return_draws=True)
    prim["n"] = [len(y1)] * len(tests1) + [len(y2)] * len(tests2)
    return prim, tb


def power(delta: float, se: float, draws: np.ndarray, crit: float) -> float:
    """Share of bootstrap worlds in which a true effect `delta` would be declared significant at critical value `crit`.
    The centred draws describe the sampling error of t; a true effect shifts t by delta/se."""
    return float((np.abs(delta / se + draws) > crit).mean())


def mde(se: float, draws: np.ndarray, crit: float, target: float = POWER_TARGET) -> float:
    """Smallest positive effect detected with probability `target` (grid search, 0.001 steps of the SE scale)."""
    grid = np.arange(0, 8 * se * crit, se / 1000)
    for d in grid:
        if power(d, se, draws, crit) >= target:
            return float(d)
    return float("nan")


def precision_table(prim: pd.DataFrame, tb: np.ndarray) -> tuple[pd.DataFrame, pd.DataFrame]:
    c_rw = float(np.quantile(np.abs(tb).max(axis=1), 0.95))     # first-step Romano-Wolf critical value
    rows, curves = [], []
    for j, r in prim.reset_index(drop=True).iterrows():
        d = tb[:, j]
        c95, c90 = float(np.quantile(np.abs(d), 0.95)), float(np.quantile(np.abs(d), 0.90))
        est, se = r.estimate, r.se_hc1
        lo95, hi95, lo90, hi90 = est - c95 * se, est + c95 * se, est - c90 * se, est + c90 * se
        row = {"test": r.test, "estimate": est, "se_hc1": se, "n": r.n,
               "crit_normal_95": 1.959964, "crit_boot_95": c95, "crit_boot_90": c90, "crit_romano_wolf_95": c_rw,
               "ci95_boot_lo": lo95, "ci95_boot_hi": hi95, "ci90_boot_lo": lo90, "ci90_boot_hi": hi90,
               "equivalence_bound_tost5": max(abs(lo90), abs(hi90)),
               "mde80_normal": (1.959964 + 0.841621) * se,
               "mde80_boot_single": mde(se, d, c95),
               "mde80_boot_adjusted": mde(se, d, c_rw),
               "p_boot_single": r.p_boot_single, "p_romano_wolf": r.p_romano_wolf}
        if r.test == "S1_ppi_to_cpi":                                   # complete proportional pass-through
            t1 = (est - 1.0) / se
            row["t_vs_one"] = t1
            row["p_boot_vs_one"] = float((np.abs(d) >= abs(t1)).mean())
            row["power_at_one_single"] = power(1.0, se, d, c95)
        rows.append(row)
        top = 3 * row["mde80_boot_adjusted"]
        for k in range(61):
            delta = top * k / 60
            curves.append({"test": r.test, "delta": delta, "power_single": power(delta, se, d, c95),
                           "power_adjusted": power(delta, se, d, c_rw)})
    return pd.DataFrame(rows), pd.DataFrame(curves)


def sample_length(df: pd.DataFrame) -> pd.DataFrame:
    """Expanding samples from the primary start: estimate, HC1 SE and normal MDE at h = 12 (exploratory)."""
    rows = []
    for stage, key, start, drivers in [("S1", "S1", S1_START, S1_DRIVERS), ("S2", "S2", S2_START, ["y_ppi"])]:
        for end in ["2005-12-01", "2010-12-01", "2015-12-01", "2019-12-01", None]:
            spec = replace(PRIMARY[key], start=start, end=end)
            y, X = lp.design(df, spec, H_TEST)
            Xv = X.to_numpy(float)
            b, u, A = lp._ols(y.to_numpy(float), Xv)
            V = lp._hc1(Xv, u, A)
            cols = list(X.columns)
            for c in drivers:
                i = cols.index(f"pos_{c}")
                rows.append({"stage": stage, "driver": c, "sample_end": str(y.index.max().date()) if end is None else end[:7],
                             "full_sample": end is None, "n": len(y), "k": X.shape[1],
                             "b_pos": b[i], "se_hc1": float(np.sqrt(V[i, i])),
                             "mde80_normal": 2.801585 * float(np.sqrt(V[i, i]))})
    return pd.DataFrame(rows)


SERIES = {"c_hfcs42": "Corn syrup HFCS-42 (USDA ERS, list)", "c_hfcs55_spliced": "Corn syrup HFCS-55 (USDA ERS, spliced)",
          "c_beet_sugar": "Beet sugar, Midwest (USDA ERS)", "c_sugar_us": "Sugar, US (World Bank)",
          "c_sugar_world": "Sugar, world (World Bank)", "c_maize": "Maize (World Bank)",
          "c_corn_sweet_ppi": "Corn sweeteners PPI (USDA ERS)", "c_aluminium": "Aluminium (World Bank)",
          "c_oil": "Crude oil (World Bank)", "c_cans_ppi": "Aluminium cans PPI (BLS)", "y_ppi": "Soft drinks PPI (BLS)",
          "y_cpi": "Carbonated drinks CPI (BLS)"}


def change_frequency(df: pd.DataFrame) -> pd.DataFrame:
    d = df.set_index("period").sort_index()
    rows = []
    for col, label in SERIES.items():
        s = d[col].dropna()
        ch = s.diff().dropna()
        ch = ch[ch.index.to_series().diff().dt.days.fillna(31).le(31)]   # consecutive months only
        win = ch[(ch.index >= S1_START) & (ch.index <= "2025-10-01")]
        rows.append({"series": col, "label": label, "first": str(s.index.min().date())[:7], "last": str(s.index.max().date())[:7],
                     "months": len(ch), "months_changed": int((ch.abs() > 1e-9).sum()),
                     "share_changed": float((ch.abs() > 1e-9).mean()),
                     "share_changed_stage1_sample": float((win.abs() > 1e-9).mean()) if len(win) else np.nan,
                     "months_stage1_sample": len(win)})
    return pd.DataFrame(rows)


def staleness_simulation(df: pd.DataFrame, reps: int = 2000) -> pd.DataFrame:
    """SIMULATED VALIDATION. True cost: monthly maize price changes (real data, 1995 to 2025). Observed cost:
    the same price recorded only in months when the HFCS-42 list price actually changed (real pattern),
    carried forward otherwise. Outcome: y = delta * true cost + AR(1) noise scaled to the soft drink PPI.
    Compare the h = 12 local projection (12 lags, month dummies) on the true and on the observed series."""
    d = df.set_index("period").sort_index().loc["1994-01-01":"2025-10-01"]
    c = d["c_maize"].to_numpy(float)
    changed = (d["c_hfcs42"].diff().abs() > 1e-9).to_numpy()
    stale = c.copy()
    for t in range(1, len(c)):
        if not changed[t]:
            stale[t] = stale[t - 1]
    rng = np.random.default_rng(SEED_SIM)
    sd_ppi = float(d["d_y_ppi"].std())
    month = d.index.month.to_numpy()
    T, H, L = len(c), 12, 12

    def design(level):
        x = np.diff(level, prepend=np.nan)
        rows, idx = [], []
        for t in range(L + 1, T - H):
            lags = [x[t - l] for l in range(1, L + 1)]
            dums = [1.0 if month[t] == m else 0.0 for m in range(2, 13)]
            rows.append([1.0, max(x[t], 0), min(x[t], 0)] + lags + dums)
            idx.append(t)
        return np.array(rows), np.array(idx)

    Xt, idx = design(c)
    Xs, _ = design(stale)
    out = []
    for delta in (0.05, 0.10, 0.20):
        bt, bs, rt, rs = [], [], 0, 0
        for _ in range(reps):
            e = np.zeros(T)
            eps = rng.normal(0, sd_ppi, T)
            for t in range(1, T):
                e[t] = 0.3 * e[t - 1] + eps[t]
            ylev = delta * c + np.cumsum(e)
            yy = ylev[idx + H] - ylev[idx - 1]
            for X, store, key in ((Xt, bt, "t"), (Xs, bs, "s")):
                b, u, A = lp._ols(yy, X)
                V = lp._hc1(X, u, A)
                store.append(b[1])
                if abs(b[1] / np.sqrt(V[1, 1])) > 1.96:
                    if key == "t":
                        rt += 1
                    else:
                        rs += 1
        out.append({"true_delta": delta, "reps": reps, "share_months_observed_change": float(changed[1:].mean()),
                    "mean_estimate_true_series": float(np.mean(bt)), "mean_estimate_stale_series": float(np.mean(bs)),
                    "attenuation_ratio": float(np.mean(bs) / np.mean(bt)),
                    "power_true_series": rt / reps, "power_stale_series": rs / reps})
    return pd.DataFrame(out)


def economic_scale(df: pd.DataFrame, tab: pd.DataFrame) -> pd.DataFrame:
    """Puts each estimate and its 95% bounds on the scale of moves that actually happened (descriptive).
    A 'typical move' is one standard deviation of the 12-month log change of the driver over the test sample;
    the implied effect is compared with one standard deviation of the 12-month change in the outcome.
    No threshold is chosen here; this only translates elasticities into the units of observed price swings."""
    d = df.set_index("period").sort_index()
    rows = []
    for test, drv, out, start in [("P1_c_hfcs42", "c_hfcs42", "y_ppi", S1_START), ("P2_c_aluminium", "c_aluminium", "y_ppi", S1_START),
                                  ("P3_c_oil", "c_oil", "y_ppi", S1_START), ("S1_ppi_to_cpi", "y_ppi", "y_cpi", S2_START)]:
        w = d.loc[start:"2025-10-01"]
        sd_x = float((d[drv] - d[drv].shift(12)).loc[w.index].std())
        sd_y = float((d[out].shift(-12) - d[out].shift(1)).loc[w.index].std())
        r = tab.set_index("test").loc[test]
        rows.append({"test": test, "sd_12m_driver_pct": sd_x, "sd_13m_outcome_pct": sd_y,
                     "effect_of_typical_move_estimate_pct": r.estimate * sd_x,
                     "effect_of_typical_move_upper95_pct": r.ci95_boot_hi * sd_x,
                     "upper95_share_of_outcome_sd": r.ci95_boot_hi * sd_x / sd_y})
    return pd.DataFrame(rows)


def main() -> None:
    OUTP.mkdir(parents=True, exist_ok=True)
    df = pd.read_parquet(GOLD)
    prim, tb = bootstrap_draws(df)
    published = pd.read_csv(OUT / "primary_tests.csv").set_index("test")
    for _, r in prim.iterrows():                                     # replication check against the published run
        p = published.loc[r.test]
        assert abs(r.estimate - p.estimate) < 1e-10 and abs(r.p_romano_wolf - p.p_romano_wolf) < 1e-12, r.test
    tab, curves = precision_table(prim, tb)
    sl, cf, st = sample_length(df), change_frequency(df), staleness_simulation(df)
    es = economic_scale(df, tab)
    es.to_csv(OUTP / "economic_scale.csv", index=False)
    tab.to_csv(OUTP / "precision_tests.csv", index=False)
    curves.to_csv(OUTP / "power_curves.csv", index=False)
    sl.to_csv(OUTP / "sample_length.csv", index=False)
    cf.to_csv(OUTP / "change_frequency.csv", index=False)
    st.to_csv(OUTP / "staleness_simulation.csv", index=False)
    (OUTP / "run_meta.json").write_text(json.dumps({
        "run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "bootstrap": {"draws": 2000, "block": 24, "seed": 20261130, "same_as_primary": True,
                      "replicates_published_primary_tests": True},
        "simulation_seed": SEED_SIM, "power_target": POWER_TARGET,
        "labels": {"precision_tests.csv": "Post-estimation analysis of pre-specified estimates (no new hypothesis tests of zero effects)",
                   "power_curves.csv": "Post-estimation analysis; power computed from the primary bootstrap",
                   "sample_length.csv": "Exploratory analysis (expanding samples)",
                   "change_frequency.csv": "Descriptive evidence",
                   "economic_scale.csv": "Descriptive translation of pre-specified estimates into observed price swings",
                   "staleness_simulation.csv": "Simulated validation (not empirical evidence)"}}, indent=1), encoding="utf-8")
    pd.set_option("display.width", 200)
    print(tab.round(3).T.to_string())
    print(sl.round(3).to_string(index=False))
    print(cf.round(3).to_string(index=False))
    print(st.round(3).to_string(index=False))
    print(es.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
