"""Run the pre-specified analysis on the Gold price chain.

    cd pipelines
    python -m fizz.estimate.run

Reads data/gold/price_chain_monthly.parquet. Writes research/outputs/ (CSV/JSON tables and
RESULTS.md). Every number in the outputs is computed here; nothing is typed in.
Specifications follow docs/analysis-plan.md (tag prereg-v1) and docs/deviations.md.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from ..net import ROOT
from . import lp, mtest, nardl

GOLD = ROOT / "data" / "gold" / "price_chain_monthly.parquet"
OUT = ROOT / "research" / "outputs"
S1_DRIVERS = ["c_hfcs42", "c_aluminium", "c_oil"]
H_TEST = 12

PRIMARY = {
    "S1": lp.LPSpec(name="S1_primary", y="y_ppi", drivers=S1_DRIVERS),
    "S2": lp.LPSpec(name="S2_primary", y="y_cpi", drivers=["y_ppi"]),
    "S1b": lp.LPSpec(name="S1b_primary", y="y_cpi", drivers=S1_DRIVERS),
}


def swap(spec: lp.LPSpec, old: str, new: str, name: str, **kw) -> lp.LPSpec:
    return replace(spec, name=name, drivers=[new if d == old else d for d in spec.drivers], **kw)


S1_START = "1995-02-01"   # first month the primary stage 1 regression can use (HFCS-42 from 1994-01 plus 12 lags)
S2_START = "1979-02-01"   # same for stage 2 (CPI carbonated drinks from 1978-01 plus 12 lags)


def robustness_specs() -> list[lp.LPSpec]:
    """Every check uses the primary sample unless docs/deviations.md names a different start.

    Without an explicit start, swapping in an input that exists from 1960 would silently
    lengthen the sample and make the comparison with the primary estimate meaningless.
    """
    s1 = replace(PRIMARY["S1"], start=S1_START)
    s2 = replace(PRIMARY["S2"], start=S2_START)
    specs = [
        replace(s1, name="S1_L6", L=6), replace(s1, name="S1_L18", L=18),
        swap(s1, "c_hfcs42", "c_sugar_us", "S1_sweet_sugar_us_from1990", start="1990-01-01"),   # deviations: from 1990m1
        swap(s1, "c_hfcs42", "c_maize", "S1_sweet_maize"),
        swap(s1, "c_hfcs42", "c_corn_sweet_ppi", "S1_sweet_corn_ppi_from1990", start="1990-01-01"),  # deviations: from 1990m1
        swap(s1, "c_hfcs42", "c_hfcs55_spliced", "S1_sweet_hfcs55_spliced"),
        swap(s1, "c_aluminium", "c_cans_ppi", "S1_pack_cans_ppi"),
        swap(s1, "c_aluminium", "c_bottles_ppi", "S1_pack_bottles_ppi"),
        swap(s1, "c_oil", "c_gas_us", "S1_energy_gas_us"),
        replace(s1, name="S1_out_ppi_industry", y="y_ppi_ind"),
        replace(s1, name="S1_out_ppi_carbonated", y="y_ppi_carb"),
        replace(s1, name="S1_only_hfcs42", drivers=["c_hfcs42"]),
        replace(s1, name="S1_only_aluminium", drivers=["c_aluminium"]),
        replace(s1, name="S1_only_oil", drivers=["c_oil"]),
        replace(s1, name="S1_relative_prices", deflate_by="z_core_cpi"),
        replace(s1, name="S1_x_2021_23", interact="inflation_2021_23"),
        replace(s1, name="S1_drop_covid", drop="covid_window"),
        replace(s1, name="S1_end_2019", end="2019-12-01"),
        swap(s1, "c_hfcs42", "c_corn_sweet_ppi", "S1_start_1985_corn_ppi", start="1985-01-01"),
        replace(s1, name="S1_start_2000", start="2000-01-01"),
        replace(s2, name="S2_L6", L=6), replace(s2, name="S2_L18", L=18),
        replace(s2, name="S2_out_cpi_nonalc_bev", y="y_cpi_nab"),
        replace(s2, name="S2_relative_prices", deflate_by="z_core_cpi"),
        replace(s2, name="S2_x_2021_23", interact="inflation_2021_23"),
        replace(s2, name="S2_drop_covid", drop="covid_window"),
        replace(s2, name="S2_end_2019", end="2019-12-01"),
        replace(s2, name="S2_end_2025_09", end="2025-09-01"),
        replace(s2, name="S2_start_1990", start="1990-01-01"),
        replace(s1, name="S1_same_sample_check"),   # must reproduce S1_primary exactly
    ]
    return specs


def aic_lag(df: pd.DataFrame, spec: lp.LPSpec, max_l: int = 18) -> int:
    """AIC-selected L for the h = 0 equation, on the common sample of L = max_l."""
    _, Xmax = lp.design(df, replace(spec, L=max_l), 0)
    best, best_aic = None, np.inf
    for L in range(1, max_l + 1):
        y, X = lp.design(df, replace(spec, L=L), 0)
        y, X = y.loc[Xmax.index], X.loc[Xmax.index]
        b, u, _ = lp._ols(y.to_numpy(float), X.to_numpy(float))
        n, k = X.shape
        aic = n * np.log((u @ u) / n) + 2 * k
        if aic < best_aic:
            best, best_aic = L, aic
    return best


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.read_parquet(GOLD)
    data_hash = hashlib.sha256(GOLD.read_bytes()).hexdigest()
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")

    # ---------------- primary local projections
    irf, bands, infl = [], {}, {}
    for key, spec in PRIMARY.items():
        out = lp.estimate(df, spec)
        irf.append(out["table"])
        bands[spec.name] = out["bands"]
        infl[key] = out["influence"]

    # ---------------- joint Wald: theta_h = 0 for h = 0..12
    jw = []
    for key in ("S1", "S2"):
        t = pd.concat(irf)[lambda d: d.spec == PRIMARY[key].name]
        for c in PRIMARY[key].drivers:
            r = t[(t.driver == c) & (t.h <= H_TEST)].sort_values("h")
            W, k = lp.joint_wald(infl[key], f"theta_{c}", list(r.h), r.theta.to_numpy())
            from scipy import stats
            jw.append({"spec": PRIMARY[key].name, "driver": c, "wald": W, "df": k, "p": float(1 - stats.chi2.cdf(W, k))})

    # ---------------- eight primary tests: Romano-Wolf + Holm
    y1, X1 = lp.design(df, PRIMARY["S1"], H_TEST)
    y2, X2 = lp.design(df, PRIMARY["S2"], H_TEST)
    tests1 = [(f"P{i+1}_{c}", f"pos_{c}") for i, c in enumerate(S1_DRIVERS)] + \
             [(f"A{i+1}_{c}", f"pos_{c}-neg_{c}") for i, c in enumerate(S1_DRIVERS)]
    tests2 = [("S1_ppi_to_cpi", "pos_y_ppi"), ("S2_ppi_to_cpi_asym", "pos_y_ppi-neg_y_ppi")]
    prim = mtest.romano_wolf([(y1, X1, tests1), (y2, X2, tests2)], draws=2000, block=24)
    prim["n"] = [len(y1)] * len(tests1) + [len(y2)] * len(tests2)

    # ---------------- robustness (pointwise only; labelled exploratory)
    rob = []
    for spec in robustness_specs():
        t = lp.estimate(df, spec, sims=2000)["table"]
        if t.empty:
            rob.append(pd.DataFrame([{"spec": spec.name, "note": "too few observations for this specification"}]))
            continue
        irf.append(t)
        rob.append(t[t.h == H_TEST])
    for key in ("S1", "S2"):
        L = aic_lag(df, PRIMARY[key])
        spec = replace(PRIMARY[key], name=f"{key}_L_aic{L}", L=L)
        t = lp.estimate(df, spec, sims=2000)["table"]
        irf.append(t)
        rob.append(t[t.h == H_TEST])

    # ---------------- NARDL and unit roots
    nar = {"S1": nardl.run(df, "y_ppi", S1_DRIVERS, start="1994-01-01"),
           "S2": nardl.run(df, "y_cpi", ["y_ppi"], start="1978-01-01")}
    ur = pd.concat([nardl.unit_roots(df, ["y_ppi"] + S1_DRIVERS, start="1994-01-01").assign(sample="1994+"),
                    nardl.unit_roots(df, ["y_cpi", "y_ppi"], start="1978-01-01").assign(sample="1978+")])

    # ---------------- diagnostics (reported, not used to choose results)
    diag = {"joint_cov_condition_number": {}, "se_ratio_jointHAC_to_HC1_h12": {}, "zero_change_share_since_1994": {}}
    t1 = pd.concat(irf)[lambda d: d.spec == "S1_primary"]
    for c in S1_DRIVERS:
        Om, _ = lp.stacked_cov(infl["S1"], f"theta_{c}", list(range(H_TEST + 1)), 25)
        w = np.linalg.eigvalsh(Om)
        diag["joint_cov_condition_number"][c] = float(w.max() / w.min())
        r12 = t1[(t1.driver == c) & (t1.h == H_TEST)].iloc[0]
        diag["se_ratio_jointHAC_to_HC1_h12"][c] = float(bands["S1_primary"][f"theta_{c}"]["se_joint"][H_TEST] / r12.se_theta)
    g = df.set_index("period")
    for c in ["c_hfcs42", "c_hfcs55_spliced", "c_sugar_us", "c_corn_sweet_ppi", "c_maize", "c_aluminium", "c_oil"]:
        d = g[c].diff()["1994-02-01":].dropna()
        diag["zero_change_share_since_1994"][c] = float((d.abs() < 1e-9).mean())
    (OUT / "diagnostics.json").write_text(json.dumps(diag, indent=1), encoding="utf-8")

    # ---------------- write
    irf_all = pd.concat(irf, ignore_index=True)
    irf_all.to_csv(OUT / "lp_irf.csv", index=False)
    (OUT / "lp_bands.json").write_text(json.dumps(bands, indent=1), encoding="utf-8")
    prim.to_csv(OUT / "primary_tests.csv", index=False)
    pd.DataFrame(jw).to_csv(OUT / "joint_wald_asymmetry.csv", index=False)
    pd.concat(rob, ignore_index=True).to_csv(OUT / "robustness_h12.csv", index=False)
    (OUT / "nardl.json").write_text(json.dumps(nar, indent=1), encoding="utf-8")
    ur.to_csv(OUT / "unit_roots.csv", index=False)
    meta = {"run_utc": stamp, "gold_sha256": data_hash, "h_test": H_TEST,
            "units": "Coefficients per 1 log point (about 1%) change in the driver; outcome in 100 x log points.",
            "primary_specs": {k: v.__dict__ for k, v in PRIMARY.items()}}
    (OUT / "run_meta.json").write_text(json.dumps(meta, indent=1, default=str), encoding="utf-8")
    write_results_md(irf_all, prim, pd.DataFrame(jw), nar, ur, meta)
    print((OUT / "RESULTS.md").read_text(encoding="utf-8"))


def write_results_md(irf, prim, jw, nar, ur, meta) -> None:
    def f(x, d=3):
        return "" if pd.isna(x) else f"{x:.{d}f}"

    L = [f"# Fizzonomics results (generated)\n\nRun {meta['run_utc']} on Gold data sha256 `{meta['gold_sha256'][:16]}…`. "
         "Generated by `python -m fizz.estimate.run`; do not edit by hand. "
         f"{meta['units']} Horizon for the primary tests: h = {meta['h_test']} months.\n",
         "## Primary tests (pre-registered family of eight)\n",
         "| Test | Estimate | SE (HC1) | t | p raw | p bootstrap | p Holm | p Romano-Wolf | n |", "|---|---|---|---|---|---|---|---|---|"]
    for _, r in prim.iterrows():
        L.append(f"| {r.test} | {f(r.estimate)} | {f(r.se_hc1)} | {f(r.t, 2)} | {f(r.p_raw)} | {f(r.p_boot_single)} | "
                 f"{f(r.p_holm)} | {f(r.p_romano_wolf)} | {r.n} |")
    L += ["\n## Primary local projections at selected horizons\n",
          "| Spec | Driver | h | b+ (SE) | b- (SE) | theta (SE) | n | sample |", "|---|---|---|---|---|---|---|---|"]
    for _, r in irf[irf.spec.isin(["S1_primary", "S2_primary", "S1b_primary"]) & irf.h.isin([0, 3, 6, 12, 24])].iterrows():
        L.append(f"| {r.spec} | {r.driver} | {r.h} | {f(r.b_pos)} ({f(r.se_pos)}) | {f(r.b_neg)} ({f(r.se_neg)}) | "
                 f"{f(r.theta)} ({f(r.se_theta)}) | {r.n} | {r.start_used} to {r.end_used} |")
    L += ["\n## Joint test of symmetry over h = 0..12 (theta_h = 0 for all h)\n", "| Spec | Driver | Wald | df | p |", "|---|---|---|---|---|"]
    for _, r in jw.iterrows():
        L.append(f"| {r.spec} | {r.driver} | {f(r.wald, 2)} | {r.df} | {f(r.p)} |")
    L += ["\n## NARDL cross-check\n"]
    for k, v in nar.items():
        L.append(f"**{k}** ({v['start']} to {v['end']}, n = {v['n']}, lags y = {v['ardl_lags_y']}, x = {v['ardl_lags_x']}). "
                 f"Bounds F = {f(v['bounds_F'], 2)}; p (all I(0)) = {f(v['bounds_p_I0'])}, p (all I(1)) = {f(v['bounds_p_I1'])}.\n")
        L += ["| Driver | L+ (SE) | L- (SE) | long-run symmetry p | short-run additive symmetry p |", "|---|---|---|---|---|"]
        for c, r in v["drivers"].items():
            L.append(f"| {c} | {f(r['L_P'])} ({f(r['se_L_P'])}) | {f(r['L_N'])} ({f(r['se_L_N'])}) | "
                     f"{f(r['wald_longrun_sym_p'])} | {f(r.get('wald_shortrun_sym_p', np.nan))} |")
        L.append("")
    L += ["## Unit-root diagnostics\n", "| Series | Form | Sample | ADF p | KPSS p (bounded 0.01 to 0.10) |", "|---|---|---|---|---|"]
    for _, r in ur.iterrows():
        L.append(f"| {r.series} | {r.form} | {r['sample']} | {f(r.adf_p)} | {f(r.kpss_p_bounded)} |")
    import json as _json
    dg = _json.loads((OUT / "diagnostics.json").read_text(encoding="utf-8"))
    L += ["\n## Diagnostics\n",
          "- Condition number of the joint covariance used for the joint Wald test (theta, h = 0..12): " +
          ", ".join(f"{k} {v:.0f}" for k, v in dg["joint_cov_condition_number"].items()) +
          ". Large values make the joint Wald test over-reject; read it with caution.",
          "- Joint HAC standard error relative to HC1 at h = 12 (theta): " +
          ", ".join(f"{k} {v:.2f}" for k, v in dg["se_ratio_jointHAC_to_HC1_h12"].items()) +
          ". Values below 1 mean the simultaneous bands are narrower than the pointwise HC1 intervals imply.",
          "- Share of months with no price change since 1994: " +
          ", ".join(f"{k} {v:.2f}" for k, v in dg["zero_change_share_since_1994"].items()) + "."]
    L.append("\nRobustness estimates at h = 12 are in `robustness_h12.csv` and every horizon in `lp_irf.csv`. "
             "They are exploratory: p-values there are not adjusted.")
    (OUT / "RESULTS.md").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
