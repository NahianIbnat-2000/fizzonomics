"""Resolve research/claims.yaml against research/outputs/ into the Evidence Explorer JSON.

Every number comes from an output file. The verdict for each claim is computed by a fixed rule,
never typed: pre-specified tests are "supported" only if the Romano-Wolf (or, for the firm layer,
wild-bootstrap Holm) p-value is below 0.05.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from .net import ROOT

OUT = ROOT / "research" / "outputs"
GOLD = ROOT / "data" / "gold"
LABELS = {
    "prespecified": "Pre-specified analysis",
    "preestimation_amendment": "Pre-estimation amendment",
    "exploratory": "Exploratory analysis",
    "post_estimation": "Post-estimation robustness investigation",
    "descriptive": "Descriptive evidence",
    "simulation": "Hypothetical simulation",
}
Z = 1.959963984540054


def _r(x, d=4):
    return None if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))) else round(float(x), d)


def _p_normal(est, se):
    return 2 * (1 - 0.5 * (1 + math.erf(abs(est / se) / math.sqrt(2)))) if se else None


class Sources:
    def __init__(self):
        self.primary = pd.read_csv(OUT / "primary_tests.csv").set_index("test")
        self.irf = pd.read_csv(OUT / "lp_irf.csv")
        self.rob = pd.read_csv(OUT / "robustness_h12.csv")
        self.head = pd.read_csv(OUT / "phase3b" / "headline_cpi_irf.csv")
        self.oil = pd.read_csv(OUT / "oil_check" / "tests_h12.csv")
        self.par = pd.read_csv(OUT / "audit" / "parsimonious_h12.csv") if (OUT / "audit" / "parsimonious_h12.csv").exists() else None
        self.firm = pd.read_csv(OUT / "firm" / "primary.csv").set_index("driver")
        self.firm_rob = pd.read_csv(OUT / "firm" / "robustness.csv")
        self.breaks = pd.read_csv(OUT / "phase3b" / "break_tests.csv").set_index("test")
        self.nardl = json.loads((OUT / "nardl.json").read_text(encoding="utf-8"))
        self.margins = pd.read_csv(OUT / "firm" / "margins_2019_vs_2022_25.csv")
        self.gold = pd.read_parquet(GOLD / "price_chain_monthly.parquet").set_index("period")

    def sample(self, spec, driver, h=12):
        g = self.irf[(self.irf.spec == spec) & (self.irf.driver == driver) & (self.irf.h == h)]
        if g.empty:
            return None
        return f"{g.start_used.iloc[0][:7]} to {g.end_used.iloc[0][:7]}"

    def row(self, s: dict) -> dict:
        k = s["kind"]
        base = {"name": s["name"], "label": LABELS[s["label"]], "label_key": s["label"]}
        if k == "primary_test":
            r = self.primary.loc[s["test"]]
            spec, drv = ("S1_primary", s["test"].split("_", 1)[1]) if s["test"][0] in "PA" else ("S2_primary", "y_ppi")
            return base | {"estimate": _r(r.estimate), "se": _r(r.se_hc1), "ci": [_r(r.estimate - Z * r.se_hc1), _r(r.estimate + Z * r.se_hc1)],
                           "p_unadjusted": _r(r.p_raw), "p_bootstrap": _r(r.p_boot_single), "p_adjusted": _r(r.p_romano_wolf),
                           "p_adjusted_method": "Romano-Wolf (8 tests)", "p_holm": _r(r.p_holm), "n": int(r.n),
                           "sample": self.sample(spec, drv), "measure": "Elasticity at 12 months"}
        if k in ("robustness", "headline", "parsimonious"):
            src = {"robustness": self.rob, "headline": self.head, "parsimonious": self.par}[k]
            g = src[(src.spec == s["spec"]) & (src.driver == s["driver"])]
            if "h" in g:
                g = g[g.h == 12]
            r = g.iloc[0]
            est, se = (r.b_pos, r.se_pos) if s["q"] == "b_pos" else (r.theta, r.se_theta)
            return base | {"estimate": _r(est), "se": _r(se), "ci": [_r(est - Z * se), _r(est + Z * se)],
                           "p_unadjusted": _r(_p_normal(est, se)), "p_unadjusted_method": "normal approximation, HC1",
                           "p_adjusted": None, "n": int(r.n), "sample": (f"{r.start_used[:7]} to {r.end_used[:7]}" if "start_used" in r and isinstance(r.start_used, str) else None),
                           "measure": "Rises minus falls at 12 months" if s["q"] == "theta" else "Elasticity at 12 months"}
        if k == "oil_check":
            r = self.oil[(self.oil.spec == s["spec"]) & (self.oil.test == s["test"])].iloc[0]
            return base | {"estimate": _r(r.estimate), "se": _r(r.se_hc1), "ci": [_r(r.estimate - Z * r.se_hc1), _r(r.estimate + Z * r.se_hc1)],
                           "p_unadjusted": _r(r.p_boot_single), "p_unadjusted_method": "single-test block bootstrap",
                           "p_adjusted": None, "n": int(r.n), "sample": f"{str(r['first'])[:7]} to {str(r['last'])[:7]}",
                           "measure": "Rises minus falls at 12 months" if s["test"].startswith("A_") else "Elasticity at 12 months"}
        if k == "firm_primary":
            r = self.firm.loc[s["driver"]]
            return base | {"estimate": _r(r.Lambda), "se": _r(r.se_cr1), "ci": [_r(r.Lambda - Z * r.se_cr1), _r(r.Lambda + Z * r.se_cr1)],
                           "p_unadjusted": _r(r.p_wcr), "p_unadjusted_method": "wild cluster restricted bootstrap",
                           "p_adjusted": _r(r.p_wcr_holm), "p_adjusted_method": "Holm (3 commodities)", "p_permutation": _r(r.p_perm),
                           "n": int(r.n), "units": int(r.units), "measure": "Margin points per 1% rise, per 10 points of cost share"}
        if k == "firm_robustness":
            r = self.firm_rob[(self.firm_rob.spec == s["spec"]) & (self.firm_rob.driver == s["driver"])].iloc[0]
            return base | {"estimate": _r(r.Lambda), "se": _r(r.se_cr1), "ci": [_r(r.Lambda - Z * r.se_cr1), _r(r.Lambda + Z * r.se_cr1)],
                           "p_unadjusted": _r(r.p_wcr), "p_unadjusted_method": "wild cluster restricted bootstrap", "p_adjusted": None,
                           "n": int(r.n), "measure": "Margin points per 1% rise, per 10 points of cost share"}
        if k == "break_test":
            r = self.breaks.loc[s["test"]]
            return base | {"estimate": _r(r.sup_wald_hc1, 2), "se": None, "ci": None, "p_unadjusted": _r(r.p_hc1_boot),
                           "p_unadjusted_method": "residual block bootstrap", "p_adjusted": _r(r.p_hc1_boot_holm), "p_adjusted_method": "Holm (5 tests)",
                           "n": int(r.n), "break_date": r.break_date_hc1[:7], "min_changes": int(r.min_nonzero_side), "measure": "sup-Wald statistic"}
        if k == "nardl":
            r = self.nardl[s["test"]]
            return base | {"estimate": _r(r["bounds_F"], 3), "se": None, "ci": None, "p_unadjusted": _r(r["bounds_p_I1"]),
                           "p_unadjusted_method": "bounds test, I(1) bound", "p_I0": _r(r["bounds_p_I0"]), "p_adjusted": None,
                           "n": int(r["n"]), "sample": f"{r['start'][:7]} to {r['end'][:7]}", "measure": "Bounds F statistic"}
        if k == "levels_since_2019":
            g = self.gold
            base19 = g.loc["2019-01-01":"2019-12-01"].mean()
            last = g.y_ppi.dropna().index.max()
            rows = [{"series": nm, "change_pct": _r(100 * np.exp((g.loc[last, c] - base19[c]) / 100) - 100, 1)}
                    for c, nm in [("y_ppi", "PPI, soft drinks"), ("y_cpi", "CPI, carbonated drinks"), ("z_core_cpi", "CPI, all items less food and energy")]]
            return base | {"table": rows, "sample": f"2019 average to {last:%Y-%m}", "measure": "% change in price index"}
        if k == "margin_change":
            rows = [{"series": r.unit_id, "change_pp": _r(r.change_pp, 1), "gm_2019": _r(r.mean_2019, 1), "gm_2022_25": _r(r.mean_2022_25, 1)}
                    for r in self.margins.itertuples()]
            return base | {"table": rows, "measure": "Gross margin change, percentage points"}
        raise ValueError(k)

    def zero_change(self):
        x = self.gold.c_hfcs42.diff().loc["1995-02-01":"2025-10-01"].dropna()
        return {"share_unchanged_months": _r((x.abs() < 1e-9).mean(), 3), "changes": int((x.abs() > 1e-9).sum()),
                "sample": "1995-02 to 2025-10"}


def verdict(claim: dict, rows: list[dict]) -> dict:
    r = rows[0]
    k = claim["specs"][0]["kind"]
    if k in ("primary_test", "firm_primary"):
        ps = [x["p_adjusted"] for x in rows if x.get("label_key") == "prespecified" and x.get("p_adjusted") is not None
              and (k != "firm_primary" or "(primary)" in x["name"])]
        ok = any(p < 0.05 for p in ps)
        return {"key": "supported" if ok else "not_supported",
                "text": "Supported after correction for multiple tests" if ok else "Not supported after correction for multiple tests"}
    if k == "break_test":
        ok = r["p_adjusted"] < 0.05 and r["min_changes"] >= 10
        return {"key": "break_found" if ok else "no_break", "text": "Break detected (bootstrap, Holm-corrected)" if ok else "No reliable break"}
    if k == "nardl":
        ok = any(x["p_unadjusted"] < 0.05 for x in rows)
        return {"key": "levels_relation" if ok else "no_levels_relation",
                "text": "Long-run relationship found" if ok else "Inconclusive: no long-run relationship at the I(1) bound"}
    if k == "levels_since_2019":
        t = {x["series"]: x["change_pct"] for x in r["table"]}
        ok = t["PPI, soft drinks"] > t["CPI, all items less food and energy"]
        return {"key": "ppi_above_core" if ok else "ppi_not_above_core", "text": "Descriptive: soft drink prices rose faster than core prices" if ok else "Descriptive"}
    if k == "margin_change":
        lower = sum(x["change_pp"] < 0 for x in r["table"])
        return {"key": "most_lower" if lower > len(r["table"]) / 2 else "not_most_lower",
                "text": f"Descriptive: {lower} of {len(r['table'])} firms had lower margins"}
    return {"key": "descriptive", "text": "Descriptive"}


def build() -> dict:
    claims = yaml.safe_load((ROOT / "research" / "claims.yaml").read_text(encoding="utf-8"))["claims"]
    S = Sources()
    out = []
    for c in claims:
        rows = [S.row(s) for s in c["specs"]]
        item = {k: c[k] for k in ("id", "hypothesis", "question", "claim", "paper", "code", "caveats", "home")} | {
            "label": LABELS[c["label"]], "label_key": c["label"], "specs": rows, "verdict": verdict(c, rows), "expect": c.get("expect")}
        if c.get("extra", {}).get("kind") == "zero_change":
            item["data_note"] = S.zero_change()
        out.append(item)
    return {"labels": LABELS, "claims": out}
