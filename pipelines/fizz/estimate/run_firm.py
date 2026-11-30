"""Firm layer run (plan section 9; details in docs/deviations.md, row "Firm layer details").

Usage, from pipelines/:   python -m fizz.estimate.run_firm
Writes research/outputs/firm/.
"""
from __future__ import annotations

import json
from dataclasses import replace
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from . import firm, mtest
from .run import GOLD, OUT, S1_DRIVERS

FIRM_GOLD = GOLD.parent / "firm_panel_quarterly.parquet"
OUTF = OUT / "firm"
BOOT, PERM, BOOT_ROB = 9_999, 4_999, 999
CLASS_GROUP = {"brand_owner": "Brand owner", "diversified_food_beverage": "Diversified", "diversified_beverage": "Diversified",
               "energy_specialist": "Energy drinks", "bottler": "Bottler", "other_nonalcoholic": "Other non-alcoholic"}
LABEL = {"c_hfcs42": "Corn syrup", "c_aluminium": "Aluminium", "c_oil": "Crude oil"}


def load(vintage: str = "latest") -> pd.DataFrame:
    f = pd.read_parquet(FIRM_GOLD)
    return f[(f.vintage == vintage) & (f.unit_id != "KDP_JDE")].copy()


def run_spec(panel, xbar, spec, boot, perm=0):
    y, X, u, t, tg, E = firm.design(panel, xbar, spec)
    pf = firm.permutation_fn(panel, xbar, spec) if perm else None
    return firm.estimate(y, X, u, t, tg, boot=boot, perm_fn=pf, perm=perm).assign(spec=spec.name), E


def class_proxy(panel, xbar, base: firm.FirmSpec) -> pd.DataFrame:
    """Alternative proxy: business-model class dummies (brand owner = reference). CR1 only, descriptive."""
    groups = panel.groupby("unit_id")["class"].first().map(CLASS_GROUP)
    rows = []
    # reuse `design` for rows and fixed effects; replace exposure columns with class x xbar
    y, X, u, t, tg, _ = firm.design(panel, xbar, base)
    fe = X[[c for c in X.columns if not c.startswith("E_x_")]]
    unit_of_row = panel.loc[X.index, "unit_id"]
    cq = pd.PeriodIndex(panel.loc[X.index, "calendar_quarter"], freq="Q")
    cols, targets = {}, {}
    for g in sorted(set(groups) - {"Brand owner"}):
        D = (unit_of_row.map(groups) == g).to_numpy(float)
        for k in base.drivers:
            names = []
            for l in range(base.L + 1):
                nm = f"{g}|{k}|{l}"
                cols[nm] = D * xbar[k].reindex((cq - l).astype(str)).to_numpy()
                names.append(nm)
            targets[(g, k)] = names
    Xc = pd.concat([pd.DataFrame(cols, index=X.index), fe], axis=1)
    keep = Xc.notna().all(axis=1).to_numpy()
    Xc, yk, uk, tk = Xc[keep], y[keep], u[keep], t[keep]
    r = firm.estimate(yk, Xc, uk, tk, {f"{g}:{k}": v for (g, k), v in targets.items()})
    r[["class", "driver"]] = r.driver.str.split(":", expand=True)
    r["units_in_class"] = r["class"].map(groups.value_counts())
    return r


def margin_change(panel) -> pd.DataFrame:
    """Exploratory: mean gross margin in 2022-2025 minus mean in 2019, by unit (calendar quarters by mid-point)."""
    p = panel.copy()
    yr = p.calendar_quarter.str[:4].astype(int)
    a = p[yr == 2019].groupby("unit_id").gross_margin.agg(["mean", "size"])
    b = p[(yr >= 2022) & (yr <= 2025)].groupby("unit_id").gross_margin.agg(["mean", "size"])
    out = a.join(b, lsuffix="_2019", rsuffix="_2022_25", how="inner")
    out["change_pp"] = out["mean_2022_25"] - out["mean_2019"]
    out["class"] = panel.groupby("unit_id")["class"].first().map(CLASS_GROUP)
    return out.reset_index()


def main() -> None:
    OUTF.mkdir(parents=True, exist_ok=True)
    prices = pd.read_parquet(GOLD)
    xbar = firm.quarterly_xbar(prices, S1_DRIVERS)
    panel = load("latest")
    base = firm.FirmSpec(name="F_primary", drivers=S1_DRIVERS)

    prim, E = run_spec(panel, xbar, base, BOOT, PERM)
    prim["p_wcr_holm"] = mtest.holm(prim.p_wcr.to_numpy())
    prim.to_csv(OUTF / "primary.csv", index=False)
    E.rename("cost_share_pct").to_frame().assign(
        class_=panel.groupby("unit_id")["class"].first().map(CLASS_GROUP)).to_csv(OUTF / "exposure.csv")

    rob = []
    for unit in sorted(panel.unit_id.unique()):
        rob.append(run_spec(panel, xbar, replace(base, name=f"F_drop_{unit}", exclude_units=[unit]), BOOT_ROB)[0])
    rob.append(run_spec(panel, xbar, replace(base, name="F_KO_without_2015_19", exclude_rows="ko_refranchising"), BOOT_ROB)[0])
    rob.append(run_spec(load("first"), xbar, replace(base, name="F_first_filed"), BOOT_ROB)[0])
    rob = pd.concat(rob)
    rob.to_csv(OUTF / "robustness.csv", index=False)

    cls = class_proxy(panel, xbar, base)
    cls.to_csv(OUTF / "class_proxy.csv", index=False)
    mc = margin_change(panel)
    mc.to_csv(OUTF / "margins_2019_vs_2022_25.csv", index=False)

    meta = {"run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "boot": BOOT, "perm": PERM,
            "boot_robustness": BOOT_ROB, "units": sorted(panel.unit_id.unique().tolist()), "dropped_units": ["KDP_JDE"],
            "xbar_last_quarter": str(xbar.dropna().index.max())}
    (OUTF / "run_meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    write_md(prim, rob, cls, mc, E, meta)
    print((OUTF / "RESULTS_FIRM.md").read_text(encoding="utf-8"))


def write_md(prim, rob, cls, mc, E, meta) -> None:
    f = lambda v, d=3: "" if pd.isna(v) else f"{v:.{d}f}"
    L = ["# Firm layer results (generated, do not edit)\n", f"Run {meta['run_utc']}. Units: {', '.join(meta['units'])}.\n",
         "Lambda: extra change in gross margin (percentage points) per 1% rise in the commodity's quarterly price, summed over",
         "quarters 0 to 4, for a unit whose pre-sample cost share is 10 points higher. Relative effect only.\n",
         "## Primary (cost-share exposure)\n",
         "| Commodity | Lambda | SE (CR1) | SE (Driscoll-Kraay) | p wild cluster bootstrap | p Holm | p permutation | n | units |",
         "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in prim.itertuples():
        L.append(f"| {LABEL[r.driver]} | {f(r.Lambda)} | {f(r.se_cr1)} | {f(r.se_dk)} | {f(r.p_wcr)} | {f(r.p_wcr_holm)} | {f(r.p_perm)} | {r.n} | {r.units} |")
    L += ["\n## Exposure (pre-sample cost share, %)\n", "| Unit | Cost share |", "| --- | --- |"]
    L += [f"| {u} | {v:.1f} |" for u, v in E.sort_values().items()]
    L += ["\n## Robustness (exploratory)\n", "| Spec | Commodity | Lambda | SE (CR1) | p wild bootstrap | n |", "| --- | --- | --- | --- | --- | --- |"]
    L += [f"| {r.spec} | {LABEL[r.driver]} | {f(r.Lambda)} | {f(r.se_cr1)} | {f(r.p_wcr)} | {r.n} |" for r in rob.itertuples()]
    L += ["\n## Business-model class proxy (descriptive; brand owner = reference; CR1 with very few units per class)\n",
          "| Class | Units | Commodity | Lambda (pp per 1%) | SE (CR1) |", "| --- | --- | --- | --- | --- |"]
    L += [f"| {r['class']} | {r['units_in_class']} | {LABEL[r['driver']]} | {f(r['Lambda'])} | {f(r['se_cr1'])} |" for r in cls.to_dict("records")]
    L += ["\n## Exploratory: gross margin, 2019 vs 2022-2025 (not pre-registered)\n",
          "| Unit | Class | 2019 mean (%) | 2022-25 mean (%) | Change (pp) | Quarters |", "| --- | --- | --- | --- | --- | --- |"]
    L += [f"| {r['unit_id']} | {r['class']} | {f(r['mean_2019'], 1)} | {f(r['mean_2022_25'], 1)} | {f(r['change_pp'], 1)} | {r['size_2019']} / {r['size_2022_25']} |" for r in mc.to_dict("records")]
    (OUTF / "RESULTS_FIRM.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
