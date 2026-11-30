"""Figures and tables for the Fizzonomics report, drawn only from research/outputs/ and data/gold/.

Usage, from the repository root:   python research/paper/make_assets.py
Writes research/paper/figures/*.pdf and research/paper/tables/*.tex. Nothing is typed in.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "research" / "outputs"
GOLD = ROOT / "data" / "gold" / "price_chain_monthly.parquet"
FIG = Path(__file__).parent / "figures"
import os
TAB = Path(os.environ.get("FIZZ_PAPER_TABLES", Path(__file__).parent / "tables"))
FIG.mkdir(exist_ok=True)
TAB.mkdir(exist_ok=True)

# Times New Roman if installed, otherwise Liberation Serif (same character widths).
names = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman"] if "Times New Roman" in names else ["Liberation Serif", "DejaVu Serif"],
    "mathtext.fontset": "stix", "font.size": 10, "axes.titlesize": 10, "axes.labelsize": 10,
    "legend.fontsize": 9, "xtick.labelsize": 9, "ytick.labelsize": 9,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e3e3e3",
    "grid.linewidth": 0.6, "axes.edgecolor": "#555555", "savefig.bbox": "tight",
})
BLUE, ORANGE, TEAL, GREY = "#2457E6", "#D9620F", "#1A9C8C", "#555555"
Z = 1.96
LAB = {"c_hfcs42": "Corn syrup (HFCS-42)", "c_aluminium": "Aluminium", "c_oil": "Crude oil", "y_ppi": "Producer prices (PPI)"}


def f(x, d=3):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "--"
    s = f"{x:.{d}f}"
    return s.replace("-", "$-$") if s.startswith("-") else s


def p_(x):
    return "$<$0.001" if x < 0.001 else f"{x:.3f}"


# ---------------------------------------------------------------- figures
def fig_levels():
    d = pd.read_parquet(GOLD).set_index("period")
    base = d.loc["2019-01-01":"2019-12-01"].mean()
    s = d.loc["2015-01-01":]
    fig, ax = plt.subplots(figsize=(6.3, 3.0))
    for col, lab, c, ls in [("y_ppi", "Producer prices: PPI, soft drinks", BLUE, "-"), ("y_cpi", "Consumer prices: CPI, carbonated drinks", ORANGE, "-"),
                            ("z_headline_cpi", "Consumer prices: CPI, all items", GREY, "--")]:
        ax.plot(s.index, 100 * np.exp((s[col] - base[col]) / 100), color=c, lw=1.6, ls=ls, label=lab)
    ax.axhline(100, color="#999999", lw=0.8)
    ax.set_ylabel("Index, 2019 average = 100")
    ax.legend(frameon=False, loc="upper left")
    fig.savefig(FIG / "f1_levels.pdf", metadata={"CreationDate": None})  # no timestamp: identical bytes on every run
    plt.close(fig)


def fig_commodities():
    d = pd.read_parquet(GOLD).set_index("period").loc["1994-01-01":]
    fig, ax = plt.subplots(figsize=(6.3, 3.0))
    for col, c in [("c_hfcs42", BLUE), ("c_aluminium", ORANGE), ("c_oil", TEAL)]:
        v = d[col]
        ax.plot(d.index, 100 * np.exp((v - v.iloc[0]) / 100), color=c, lw=1.3, label=LAB[col])
    ax.set_yscale("log")
    ax.set_yticks([50, 100, 200, 400, 800])
    ax.get_yaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.set_ylabel("Index, January 1994 = 100 (log scale)")
    ax.legend(frameon=False, loc="upper left")
    fig.savefig(FIG / "f2_commodities.pdf", metadata={"CreationDate": None})  # no timestamp: identical bytes on every run
    plt.close(fig)


def _irf_panel(ax, g, title, show_legend=False):
    h = g.h.to_numpy()
    for b, se, c, lab in [("b_pos", "se_pos", BLUE, "Rises: % price rise per 1% input rise"),
                          ("b_neg", "se_neg", ORANGE, "Falls: % price fall per 1% input fall")]:
        ax.fill_between(h, g[b] - Z * g[se], g[b] + Z * g[se], color=c, alpha=0.12, lw=0)
        ax.plot(h, g[b], color=c, lw=1.6, label=lab)
    ax.axhline(0, color=GREY, lw=0.8)
    ax.axvline(12, color="#999999", lw=0.7, ls=":")
    ax.set_title(title)
    ax.set_xticks([0, 6, 12, 18, 24])
    if show_legend:
        ax.legend(frameon=False, loc="upper left")


def fig_irf():
    d = pd.read_csv(OUT / "lp_irf.csv")
    g1 = d[d.spec == "S1_primary"]
    fig, axs = plt.subplots(1, 3, figsize=(6.6, 2.6), sharey=True)
    for ax, c in zip(axs, ["c_hfcs42", "c_aluminium", "c_oil"]):
        _irf_panel(ax, g1[g1.driver == c].sort_values("h"), LAB[c])
    axs[0].set_ylabel("% per 1% input change")
    axs[1].set_xlabel("Months after the input price change")
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=2, frameon=False, bbox_to_anchor=(0.5, -0.2))
    fig.savefig(FIG / "f3_irf_stage1.pdf", metadata={"CreationDate": None})  # no timestamp: identical bytes on every run
    plt.close(fig)
    g2 = d[(d.spec == "S2_primary") & (d.driver == "y_ppi")].sort_values("h")
    fig, ax = plt.subplots(figsize=(4.2, 2.8))
    _irf_panel(ax, g2, "Producer prices to shelf prices", show_legend=False)
    ax.set_ylabel("% per 1% PPI change")
    ax.set_xlabel("Months after the PPI change")
    h, l = ax.get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=1, frameon=False, bbox_to_anchor=(0.5, -0.2))
    fig.savefig(FIG / "f4_irf_stage2.pdf", metadata={"CreationDate": None})  # no timestamp: identical bytes on every run
    plt.close(fig)


def fig_rolling():
    r = pd.read_csv(OUT / "phase3b" / "rolling_h12.csv")
    fig, axs = plt.subplots(1, 2, figsize=(6.6, 2.7))
    for ax, (s, c, title) in zip(axs, [("S1_only_oil_extra", "c_oil", "Oil to producer prices (oil only)"),
                                      ("S2_primary", "y_ppi", "Producer to shelf prices")]):
        g = r[(r.spec == s) & (r.driver == c)].copy()
        x = pd.to_datetime(g.window_end)
        ax.fill_between(x, g.b_pos - Z * g.se_pos, g.b_pos + Z * g.se_pos, color=BLUE, alpha=0.12, lw=0)
        ax.plot(x, g.b_pos, color=BLUE, lw=1.5)
        ax.axhline(0, color=GREY, lw=0.8)
        ax.set_title(title)
        ax.xaxis.set_major_locator(matplotlib.dates.YearLocator(5 if s.startswith('S1') else 10))
        ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%Y"))
        ax.set_xlabel("Last month of the 15-year window")
    axs[0].set_ylabel("12-month response to a 1% rise (%)")
    fig.savefig(FIG / "f5_rolling.pdf", metadata={"CreationDate": None})  # no timestamp: identical bytes on every run
    plt.close(fig)


NAME = {"KO": "Coca-Cola", "PEP": "PepsiCo", "KDP": "Keurig Dr Pepper", "MNST": "Monster Beverage", "CELH": "Celsius",
        "COKE": "Coca-Cola Consolidated", "FIZZ": "National Beverage", "COCO": "Vita Coco", "KDP_DPS": "Dr Pepper Snapple"}


def fig_margins():
    m = pd.read_csv(OUT / "firm" / "margins_2019_vs_2022_25.csv").sort_values("change_pp")
    fig, ax = plt.subplots(figsize=(5.6, 2.7))
    cols = [BLUE if v >= 0 else ORANGE for v in m.change_pp]
    ax.barh([NAME[u] for u in m.unit_id], m.change_pp, color=cols, height=0.55)
    for i, v in enumerate(m.change_pp):
        ax.text(v + (0.15 if v >= 0 else -0.15), i, f"{v:+.1f}", va="center", ha="left" if v >= 0 else "right", fontsize=9)
    ax.axvline(0, color=GREY, lw=0.8)
    ax.set_xlim(m.change_pp.min() - 1.6, m.change_pp.max() + 1.6)
    ax.set_xlabel("Change in gross margin, percentage points")
    ax.grid(axis="y", visible=False)
    fig.savefig(FIG / "f6_margins.pdf", metadata={"CreationDate": None})  # no timestamp: identical bytes on every run
    plt.close(fig)


# ---------------------------------------------------------------- tables
def write(name, body):
    (TAB / name).write_text(body, encoding="utf-8")


def tab_descriptive():
    d = pd.read_parquet(GOLD).set_index("period")
    rows = []
    for col, lab, start in [("y_ppi", "PPI, soft drinks (WPU0262)", "1995-02-01"), ("y_cpi", "CPI, carbonated drinks (CUUR0000SEFN01)", "1979-02-01"),
                            ("z_core_cpi", "CPI, all items less food and energy (CUUR0000SA0L1E)", "1995-02-01"),
                            ("c_hfcs42", "Corn syrup, HFCS-42 (USDA ERS)", "1995-02-01"), ("c_aluminium", "Aluminium (World Bank)", "1995-02-01"),
                            ("c_oil", "Crude oil, average (World Bank)", "1995-02-01")]:
        x = d[col].diff().loc[start:"2025-10-01"].dropna()
        rows.append(f"{lab} & {x.index.min():%Y-%m} & {len(x)} & {f(x.mean(), 2)} & {f(x.std(), 2)} & {f(x.min(), 1)} & {f(x.max(), 1)} & {100 * (x.abs() < 1e-9).mean():.0f} \\\\")
    write("t_descriptive.tex", "\n".join(rows))


def tab_primary():
    p = pd.read_csv(OUT / "primary_tests.csv")
    lab = {"P1_c_hfcs42": ("P1", "Corn syrup rises pass to PPI"), "P2_c_aluminium": ("P2", "Aluminium rises pass to PPI"),
           "P3_c_oil": ("P3", "Oil rises pass to PPI"), "A1_c_hfcs42": ("A1", "Corn syrup: rises $\\neq$ falls"),
           "A2_c_aluminium": ("A2", "Aluminium: rises $\\neq$ falls"), "A3_c_oil": ("A3", "Oil: rises $\\neq$ falls"),
           "S1_ppi_to_cpi": ("S1", "PPI rises pass to CPI"), "S2_ppi_to_cpi_asym": ("S2", "PPI to CPI: rises $\\neq$ falls")}
    rows = [f"{lab[r.test][0]} & {lab[r.test][1]} & {f(r.estimate)} & ({f(r.se_hc1)}) & {p_(r.p_raw)} & {p_(r.p_boot_single)} & {p_(r.p_holm)} & {p_(r.p_romano_wolf)} \\\\"
            for r in p.itertuples()]
    write("t_primary.tex", "\n".join(rows))


def tab_robust():
    r = pd.read_csv(OUT / "robustness_h12.csv").dropna(subset=["b_pos"])
    pick = [("S1_L6", "6 lags"), ("S1_L18", "18 lags"), ("S1_only_oil", "Oil as the only input"), ("S1_relative_prices", "Prices relative to core CPI"),
            ("S1_drop_covid", "Drop March 2020 to June 2021"), ("S1_end_2019", "Sample ends December 2019"),
            ("S1_start_2000", "Sample starts January 2000"), ("S1_out_ppi_industry", "Industry PPI (PCU312111312111)"),
            ("S1_sweet_corn_ppi_from1990", "Corn sweetener PPI as sweetener"), ("S1_pack_cans_ppi", "Aluminium can PPI as packaging")]
    rows = []
    for s, l in pick:
        g = r[(r.spec == s) & (r.driver == "c_oil")]
        if g.empty:
            continue
        g = g.iloc[0]
        rows.append(f"{l} & {int(g.n)} & {f(g.b_pos)} & ({f(g.se_pos)}) & {f(g.theta)} & ({f(g.se_theta)}) \\\\")
    write("t_robust_oil.tex", "\n".join(rows))
    rows = []
    for s, l in [("S2_L6", "6 lags"), ("S2_L18", "18 lags"), ("S2_relative_prices", "Prices relative to core CPI"), ("S2_drop_covid", "Drop March 2020 to June 2021"),
                 ("S2_end_2019", "Sample ends December 2019"), ("S2_start_1990", "Sample starts January 1990"),
                 ("S2_out_cpi_nonalc_bev", "CPI, nonalcoholic beverages")]:
        g = r[(r.spec == s) & (r.driver == "y_ppi")]
        if g.empty:
            continue
        g = g.iloc[0]
        rows.append(f"{l} & {int(g.n)} & {f(g.b_pos)} & ({f(g.se_pos)}) & {f(g.theta)} & ({f(g.se_theta)}) \\\\")
    write("t_robust_s2.tex", "\n".join(rows))


def tab_breaks():
    b = pd.read_csv(OUT / "phase3b" / "break_tests.csv")
    lab = {"S1_primary:c_hfcs42": "Corn syrup to PPI", "S1_primary:c_aluminium": "Aluminium to PPI", "S1_primary:c_oil": "Oil to PPI",
           "S1_primary:c_hfcs42+c_aluminium+c_oil": "All three inputs to PPI", "S2_primary:y_ppi": "PPI to CPI"}
    rows = [f"{lab[r.test]} & {r.restrictions} & {f(r.sup_wald_hc1, 1)} & {f(r.crit_5pct_asy, 1)} & {f(r.crit_5pct_boot, 1)} & {p_(r.p_hc1_boot)} & {p_(r.p_hc1_boot_holm)} & {p_(r.p_nw_boot)} & {r.break_date_hc1[:7]} & {r.min_nonzero_side} \\\\"
            for r in b.itertuples()]
    write("t_breaks.tex", "\n".join(rows))


def tab_oilcheck():
    p = pd.read_csv(OUT / "primary_tests.csv").set_index("test")
    o = pd.read_csv(OUT / "oil_check" / "tests_h12.csv")
    hd = pd.read_csv(OUT / "phase3b" / "headline_cpi_irf.csv")
    hd = hd[(hd.h == 12) & (hd.driver == "c_oil")].iloc[0]
    rows = [f"Full sample, core CPI control (pre-registered) & {int(p.loc['P3_c_oil'].n)} & {f(p.loc['P3_c_oil'].estimate)} & ({f(p.loc['P3_c_oil'].se_hc1)}) & {p_(p.loc['P3_c_oil'].p_boot_single)} & {f(p.loc['A3_c_oil'].estimate)} & ({f(p.loc['A3_c_oil'].se_hc1)}) & {p_(p.loc['A3_c_oil'].p_boot_single)} \\\\",
            f"Full sample, headline CPI control & {int(hd.n)} & {f(hd.b_pos)} & ({f(hd.se_pos)}) & -- & {f(hd.theta)} & ({f(hd.se_theta)}) & -- \\\\"]
    for s, l in [("C1_S1_pre_break", "C1: regressor months to September 2019 (outcomes before the break)"),
                 ("C2_S1_relative_to_food", "C2: prices relative to CPI food at home"),
                 ("C3_S1_food_lags", "C3: lagged food-at-home inflation as a control")]:
        P = o[(o.spec == s) & (o.test == "P_c_oil")].iloc[0]
        A = o[(o.spec == s) & (o.test == "A_c_oil")].iloc[0]
        rows.append(f"{l} & {int(P.n)} & {f(P.estimate)} & ({f(P.se_hc1)}) & {p_(P.p_boot_single)} & {f(A.estimate)} & ({f(A.se_hc1)}) & {p_(A.p_boot_single)} \\\\")
    write("t_oilcheck.tex", "\n".join(rows))


def tab_nardl():
    n = json.loads((OUT / "nardl.json").read_text(encoding="utf-8"))
    rows = []
    for k, l in [("S1", "Inputs to PPI"), ("S2", "PPI to CPI")]:
        r = n[k]
        c = r["bounds_crit"]
        lo = c.get("lower_5", c.get("5%", {}).get("lower") if isinstance(c.get("5%"), dict) else None)
        rows.append(f"{l} & {r['start'][:7]} to {r['end'][:7]} & {r['n']} & {f(r['bounds_F'], 2)} & {p_(r['bounds_p_I0'])} & {p_(r['bounds_p_I1'])} \\\\")
    write("t_nardl.tex", "\n".join(rows))


def tab_parsimonious():
    p = pd.read_csv(OUT / "audit" / "parsimonious_h12.csv")
    lab = {"S1_L12_primary": "Inputs to PPI, 12 lags (primary)", "S1_L3": "Inputs to PPI, 3 lags", "S1_L1": "Inputs to PPI, 1 lag",
           "S1_oil_only_L3": "Oil only, 3 lags", "S2_L12_primary": "PPI to CPI, 12 lags (primary)", "S2_L3": "PPI to CPI, 3 lags"}
    rows = []
    for r in p[p.driver.isin(["c_oil", "y_ppi"])].itertuples():
        rows.append(f"{lab[r.spec]} & {LAB[r.driver]} & {r.k} & {f(r.b_pos)} & ({f(r.se_pos)}) & {f(r.theta)} & ({f(r.se_theta)}) \\\\")
    write("t_parsimonious.tex", "\n".join(rows))


TESTLAB = {"P1_c_hfcs42": ("P1", "Corn syrup rises"), "P2_c_aluminium": ("P2", "Aluminium rises"), "P3_c_oil": ("P3", "Crude oil rises"),
           "A1_c_hfcs42": ("A1", "Corn syrup asymmetry"), "A2_c_aluminium": ("A2", "Aluminium asymmetry"), "A3_c_oil": ("A3", "Crude oil asymmetry"),
           "S1_ppi_to_cpi": ("S1", "PPI rises to CPI"), "S2_ppi_to_cpi_asym": ("S2", "PPI to CPI asymmetry")}


def tab_precision():
    p = pd.read_csv(OUT / "precision" / "precision_tests.csv")
    rows = []
    for r in p.itertuples():
        i, lab = TESTLAB[r.test]
        rows.append(f"{i} & {lab} & {f(r.estimate)} & [{f(r.ci95_boot_lo)}, {f(r.ci95_boot_hi)}] & {f(r.crit_boot_95, 2)} & "
                    f"{f(r.mde80_boot_single)} & {f(r.mde80_boot_adjusted)} & {f(r.equivalence_bound_tost5)} \\\\")
    write("t_precision.tex", "\n".join(rows))


def tab_firm():
    p = pd.read_csv(OUT / "firm" / "primary.csv")
    rb = pd.read_csv(OUT / "firm" / "robustness.csv")
    loo = rb[rb.spec.str.startswith("F_drop_")]
    rows = []
    for r in p.itertuples():
        g = loo[loo.driver == r.driver]
        rows.append(f"{LAB[r.driver].replace(' (HFCS-42)', '')} & {f(r.Lambda)} & ({f(r.se_cr1)}) & ({f(r.se_dk)}) & {p_(r.p_wcr)} & {p_(r.p_perm)} & {f(g.Lambda.min(), 2)} to {f(g.Lambda.max(), 2)} \\\\")
    write("t_firm.tex", "\n".join(rows))
    ex = pd.read_csv(OUT / "firm" / "exposure.csv").sort_values("cost_share_pct")
    m = pd.read_csv(OUT / "firm" / "margins_2019_vs_2022_25.csv").set_index("unit_id")
    rows = []
    for r in ex.itertuples():
        mc = m.loc[r.unit_id] if r.unit_id in m.index else None
        rows.append(f"{NAME[r.unit_id]} & {r.class_} & {r.cost_share_pct:.1f} & "
                    + (f"{mc.mean_2019:.1f} & {mc.mean_2022_25:.1f} & {mc.change_pp:+.1f}".replace("-", "$-$") if mc is not None else "-- & -- & --") + " \\\\")
    write("t_firm_units.tex", "\n".join(rows))


if __name__ == "__main__":
    fig_levels(); fig_commodities(); fig_irf(); fig_rolling(); fig_margins()
    tab_descriptive(); tab_primary(); tab_robust(); tab_breaks(); tab_oilcheck(); tab_nardl(); tab_firm(); tab_parsimonious(); tab_precision()
    print("figures:", sorted(p.name for p in FIG.glob("*.pdf")))
    print("tables:", sorted(p.name for p in TAB.glob("*.tex")))


# ---------------------------------------------------------------- in-text numbers as LaTeX macros
HN = {12: "twelve", 24: "twentyfour"}


def numbers():
    import sys
    sys.path.insert(0, str(ROOT / "pipelines"))
    from dataclasses import replace
    from fizz.estimate import lp
    from fizz.estimate.run import PRIMARY, S1_START
    N = {}
    d = pd.read_parquet(GOLD).set_index("period")
    base = d.loc["2019-01-01":"2019-12-01"].mean()
    last = d.y_ppi.dropna().index.max()
    N["LastMonth"] = f"{last:%B %Y}"
    rise = {}
    for col, k in [("y_ppi", "PPI"), ("y_cpi", "CPI"), ("z_core_cpi", "Core"), ("z_headline_cpi", "Headline"), ("z_food_cpi", "Food")]:
        rise[k] = np.exp((d.loc[last, col] - base[col]) / 100)
        N[f"Rise{k}"] = f"{100 * rise[k] - 100:.0f}"
    # consumer-side relative prices compare consumer price indexes only (CPI carbonated drinks / CPI all items or food at home)
    N["RelCpiHeadline"] = f"{100 * rise['CPI'] / rise['Headline'] - 100:.0f}"
    N["RelCpiFood"] = f"{100 * rise['CPI'] / rise['Food'] - 100:.0f}"
    x = d.c_hfcs42.diff().loc["1995-02-01":"2025-10-01"].dropna()
    nz = x[x.abs() > 1e-9]
    N["HfcsZeroShare"] = f"{100 * (x.abs() < 1e-9).mean():.0f}"
    N["HfcsChanges"] = f"{len(nz)}"
    N["HfcsJanShare"] = f"{100 * (nz.index.month == 1).mean():.0f}"
    irf = pd.read_csv(OUT / "lp_irf.csv")
    g = irf[(irf.spec == "S1_primary")]
    for c, k in [("c_oil", "Oil"), ("c_aluminium", "Alu"), ("c_hfcs42", "Hfcs")]:
        for h in (12, 24):
            r = g[(g.driver == c) & (g.h == h)].iloc[0]
            N[f"{k}BposH{HN[h]}"] = f(r.b_pos); N[f"{k}BnegH{HN[h]}"] = f(r.b_neg); N[f"{k}ThetaH{HN[h]}"] = f(r.theta)
            N[f"{k}SeposH{HN[h]}"] = f(r.se_pos); N[f"{k}SethetaH{HN[h]}"] = f(r.se_theta)
    r2 = irf[(irf.spec == "S2_primary") & (irf.h == 12)].iloc[0]
    N["StwoBneg"] = f(r2.b_neg); N["StwoSeneg"] = f(r2.se_neg)
    b1 = irf[(irf.spec == "S1b_primary") & (irf.h == 12) & (irf.driver == "c_oil")].iloc[0]
    N["RedOilBpos"] = f(b1.b_pos, 2); N["RedOilBneg"] = f(b1.b_neg, 2)
    bands = json.loads((OUT / "lp_bands.json").read_text(encoding="utf-8"))
    crit = [v["crit_sup_t_95"] for v in bands["S1_primary"].values()]
    N["SuptMin"], N["SuptMax"] = f"{min(crit):.2f}", f"{max(crit):.2f}"
    dg = json.loads((OUT / "diagnostics.json").read_text(encoding="utf-8"))
    N["CondMin"], N["CondMax"] = f"{min(dg['joint_cov_condition_number'].values()):.0f}", f"{max(dg['joint_cov_condition_number'].values()):.0f}"
    ratio = dg["se_ratio_jointHAC_to_HC1_h12"].values()
    N["RatioMin"], N["RatioMax"] = f"{min(ratio):.2f}", f"{max(ratio):.2f}"
    jw = pd.read_csv(OUT / "joint_wald_asymmetry.csv").set_index("driver")
    N["JwAluP"] = f"{jw.loc['c_aluminium', 'p']:.2f}"; N["JwStwoP"] = f"{jw.loc['y_ppi', 'p']:.3f}"
    # coefficients either side of the estimated oil break (same regression as the sup-Wald at its argmax)
    bt = pd.read_csv(OUT / "phase3b" / "break_tests.csv").set_index("test")
    brk = bt.loc["S1_primary:c_oil", "break_date_hc1"]
    s1 = replace(PRIMARY["S1"], start=S1_START)
    y, X = lp.design(pd.read_parquet(GOLD), s1, 12)
    D = (X.index >= brk).astype(float)
    Xa = X.copy()
    for s in ("pos", "neg"):
        Xa[f"{s}_c_oil_post"] = X[f"{s}_c_oil"] * D
    bb, u, A = lp._ols(y.to_numpy(float), Xa.to_numpy(float))
    V = lp._hc1(Xa.to_numpy(float), u, A)
    i = {c: j for j, c in enumerate(Xa.columns)}
    def comb(a, b=None):
        w = np.zeros(len(bb)); w[i[a]] = 1
        if b: w[i[b]] = 1
        return w @ bb, np.sqrt(w @ V @ w)
    for key, args in [("PreBpos", ("pos_c_oil",)), ("PreBneg", ("neg_c_oil",)),
                      ("PostBpos", ("pos_c_oil", "pos_c_oil_post")), ("PostBneg", ("neg_c_oil", "neg_c_oil_post"))]:
        e, s = comb(*args)
        N[f"Brk{key}"], N[f"Brk{key}Se"] = f(e, 2), f(s, 2)
    N["BrkPostMonths"] = f"{int(D.sum())}"
    N["BrkDate"] = pd.Timestamp(brk).strftime("%B %Y")
    rl = pd.read_csv(OUT / "phase3b" / "rolling_h12.csv")
    o = rl[rl.spec == "S1_only_oil_extra"]; o_t = o.b_pos / o.se_pos
    N["RollOilMin"], N["RollOilMax"], N["RollOilTmax"] = f(o.b_pos.min(), 2), f(o.b_pos.max(), 2), f(o_t.max(), 2)
    s2 = rl[rl.spec == "S2_primary"]; early = s2[(pd.to_datetime(s2.window_end) >= "1994-01-01") & (pd.to_datetime(s2.window_end) < "2003-01-01")]; N["RollStwoEarlyShareSig"] = f"{100 * ((early.b_pos / early.se_pos) >= 1.96).mean():.0f}"; late = s2[pd.to_datetime(s2.window_end) >= "2017-01-01"]
    N["RollStwoEarlyMed"] = f(early.b_pos.median(), 2)
    N["RollStwoLateMed"] = f(late.b_pos.median(), 2)
    N["RollStwoLateShareSig"] = f"{100 * ((late.b_pos / late.se_pos) >= 1.96).mean():.0f}"
    N["RollStwoLateMin"], N["RollStwoLateMax"] = f(late.b_pos.min(), 2), f(late.b_pos.max(), 2)
    N["RollStwoMax"] = f(s2.b_pos.max(), 2)
    N["RollK"] = f"{int(rl[rl.spec == 'S1_primary'].k.iloc[0])}"
    m = pd.read_csv(OUT / "firm" / "margins_2019_vs_2022_25.csv")
    for u, k in [("KO", "KO"), ("PEP", "PEP"), ("KDP", "KDP"), ("MNST", "MNST"), ("FIZZ", "FIZZ"), ("CELH", "CELH"), ("COKE", "COKE")]:
        N[f"Gm{k}"] = f"{m.set_index('unit_id').loc[u, 'change_pp']:+.1f}".replace("-", "$-$")
    ex = pd.read_csv(OUT / "firm" / "exposure.csv")
    N["ExpMin"], N["ExpMax"] = f"{ex.cost_share_pct.min():.0f}", f"{ex.cost_share_pct.max():.0f}"
    fp = pd.read_csv(OUT / "firm" / "primary.csv").set_index("driver")
    N["FirmN"] = f"{int(fp.n.iloc[0])}"; N["FirmUnits"] = f"{int(fp.units.iloc[0])}"
    N["FirmAlu"] = f(fp.loc["c_aluminium", "Lambda"]); N["FirmAluSe"] = f(fp.loc["c_aluminium", "se_cr1"])
    N["FirmAluTen"] = f(10 * fp.loc["c_aluminium", "Lambda"], 2)
    N["FirmAluLo"] = f(10 * (fp.loc["c_aluminium", "Lambda"] - Z * fp.loc["c_aluminium", "se_cr1"]), 1)
    N["FirmAluHi"] = f(10 * (fp.loc["c_aluminium", "Lambda"] + Z * fp.loc["c_aluminium", "se_cr1"]), 1)
    N["FirmMinP"] = f"{fp.p_wcr.min():.2f}"
    p = pd.read_csv(OUT / "primary_tests.csv")
    N["MinRW"] = f"{p.p_romano_wolf.min():.2f}"
    N["JwMaxRej"] = f"{jw.drop(index='c_aluminium').p.max():.3f}"
    from fizz.manifest import combined, tree, sha
    N["PaperVersion"] = (Path(__file__).parent / "VERSION").read_text(encoding="utf-8").strip()
    N["DataSnapshot"] = sha(GOLD)[:12]
    N["OutputsHash"] = combined(tree(OUT))[:12]
    cov = pd.read_csv(OUT / "audit" / "coverage_simulation.csv").set_index("lags")
    N["CovTwelve"] = f"{100 * cov.loc[12, 'coverage_hc1_b_pos']:.1f}"; N["CovThree"] = f"{100 * cov.loc[3, 'coverage_hc1_b_pos']:.1f}"
    N["CovThetaTwelve"] = f"{100 * cov.loc[12, 'coverage_hc1_theta']:.1f}"; N["CovThetaThree"] = f"{100 * cov.loc[3, 'coverage_hc1_theta']:.1f}"
    N["CovReps"] = f"{int(cov.reps.iloc[0]):,}"; N["CovMeanTwelve"] = f(cov.loc[12, "mean_b_pos"], 3); N["CovSdTwelve"] = f(cov.loc[12, "sd_b_pos"], 3)
    N["CovSdThree"] = f(cov.loc[3, "sd_b_pos"], 3)
    r12 = irf[(irf.spec == "S1_primary") & (irf.h == 12)].iloc[0]; N["DofFactor"] = f"{r12.n / (r12.n - r12.k):.2f}"; N["DofSe"] = f"{100 * (np.sqrt(r12.n / (r12.n - r12.k)) - 1):.0f}"
    pr = pd.read_csv(OUT / "precision" / "precision_tests.csv").set_index("test")
    es = pd.read_csv(OUT / "precision" / "economic_scale.csv").set_index("test")
    sl = pd.read_csv(OUT / "precision" / "sample_length.csv")
    cf = pd.read_csv(OUT / "precision" / "change_frequency.csv").set_index("series")
    st = pd.read_csv(OUT / "precision" / "staleness_simulation.csv")
    o, s1, h = pr.loc["P3_c_oil"], pr.loc["S1_ppi_to_cpi"], pr.loc["P1_c_hfcs42"]
    N["CritRW"] = f(o.crit_romano_wolf_95, 2); N["CritBootMin"] = f(pr.crit_boot_95.min(), 2); N["CritBootMax"] = f(pr.crit_boot_95.max(), 2)
    N["OilBootLo"], N["OilBootHi"] = f(o.ci95_boot_lo), f(o.ci95_boot_hi)
    N["OilMdeSingle"], N["OilMdeAdj"], N["OilEquiv"] = f(o.mde80_boot_single, 2), f(o.mde80_boot_adjusted, 2), f(o.equivalence_bound_tost5, 2)
    _m = pr.loc[["P1_c_hfcs42", "P2_c_aluminium", "P3_c_oil"]].mde80_boot_adjusted
    N["MdeAdjMinTen"], N["MdeAdjMaxTen"] = f(10 * _m.min(), 1), f(10 * _m.max(), 1)
    N["OilSeNeeded"] = f(0.1 * o.se_hc1 / o.mde80_boot_adjusted, 3)
    N["HfcsBootLo"], N["HfcsBootHi"], N["HfcsEquiv"] = f(h.ci95_boot_lo), f(h.ci95_boot_hi), f(h.equivalence_bound_tost5, 2)
    N["SOneBootLo"], N["SOneBootHi"] = f(s1.ci95_boot_lo, 2), f(s1.ci95_boot_hi, 2)
    N["SOnePOne"] = f(s1.p_boot_vs_one, 3); N["SOneMdeAdj"] = f(s1.mde80_boot_adjusted, 2)
    N["MdeAdjMin"], N["MdeAdjMax"] = f(pr.loc[["P1_c_hfcs42", "P2_c_aluminium", "P3_c_oil"]].mde80_boot_adjusted.min(), 2), f(pr.loc[["P1_c_hfcs42", "P2_c_aluminium", "P3_c_oil"]].mde80_boot_adjusted.max(), 2)
    for t, k in [("P3_c_oil", "Oil"), ("P1_c_hfcs42", "Hfcs"), ("P2_c_aluminium", "Alu"), ("S1_ppi_to_cpi", "SOne")]:
        e = es.loc[t]
        N[f"{k}TypSd"] = f(e.sd_12m_driver_pct, 0); N[f"{k}TypUpper"] = f(e.effect_of_typical_move_upper95_pct, 1)
        N[f"{k}TypShare"] = f(e.upper95_share_of_outcome_sd, 1)
    N["PpiSdThirteen"] = f(es.loc["P3_c_oil", "sd_13m_outcome_pct"], 1)
    g = sl[(sl.stage == "S1") & (sl.driver == "c_oil")].set_index("sample_end")
    N["OilSeTwoThousandTen"] = f(g.loc["2010-12", "se_hc1"], 3); N["OilSeTwentyFifteen"] = f(g.loc["2015-12", "se_hc1"], 3)
    N["OilSeFull"] = f(g[g.full_sample].se_hc1.iloc[0], 3)
    N["HfcsShareChanged"] = f"{100 * cf.loc['c_hfcs42', 'share_changed_stage1_sample']:.0f}"
    N["HfcsChanges"] = f"{int(cf.loc['c_hfcs42', 'months_changed'])}"
    N["HfcsFiveShareChanged"] = f"{100 * cf.loc['c_hfcs55_spliced', 'share_changed_stage1_sample']:.0f}"
    N["MaizeShareChanged"] = f"{100 * cf.loc['c_maize', 'share_changed_stage1_sample']:.0f}"
    N["SugarUsShareChanged"] = f"{100 * cf.loc['c_sugar_us', 'share_changed_stage1_sample']:.0f}"
    N["StaleAttMin"], N["StaleAttMax"] = f(st.attenuation_ratio.min(), 2), f(st.attenuation_ratio.max(), 2)
    N["StaleReps"] = f"{int(st.reps.iloc[0]):,}"
    N["Spec"] = None
    lines = [f"\\newcommand{{\\N{k}}}{{{v}}}" for k, v in N.items() if v is not None]
    write("numbers.tex", "\n".join(lines) + "\n")


if __name__ == "__main__":
    numbers()
    print((TAB / "numbers.tex").read_text(encoding="utf-8"))
