"""Gold layer: research-ready tables defined by docs/analysis-plan.md and docs/deviations.md.

Transformations only. Nothing here estimates a model or fills a missing value.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# Gold variable name -> Silver series_id. Levels enter as 100 * ln(value).
OUTCOMES = {
    "y_ppi": "WPU0262",              # stage 1 outcome, stage 2 driver (primary)
    "y_ppi_ind": "PCU312111312111",
    "y_ppi_carb": "WPU02621001",
    "y_ppi_carb_ind": "PCU3121113121112",
    "y_cpi": "CUUR0000SEFN01",       # stage 2 outcome (primary)
    "y_cpi_nab": "CUUR0000SAF114",
    "z_core_cpi": "CUUR0000SA0L1E",  # control
    "z_headline_cpi": "CUUR0000SA0",  # robustness control (Phase 3b); missing until fetched
    "z_food_cpi": "CUUR0000SAF11",    # oil check after the Phase 3b break; missing until fetched
}
DRIVERS = {
    "c_hfcs42": "ers:hfcs42",                 # primary sweetener (deviation of 2026-11-30)
    "c_sugar_us": "pinksheet:sugar_us",        # original pre-registered sweetener, robustness
    "c_sugar_world": "pinksheet:sugar_world",
    "c_maize": "pinksheet:maize",
    "c_corn_sweet_ppi": "ers:corn_sweetener_ppi",
    "c_beet_sugar": "ers:beet_sugar_midwest",
    "c_aluminium": "pinksheet:aluminium",      # primary packaging
    "c_oil": "pinksheet:crude_oil_avg",        # primary energy
    "c_gas_us": "pinksheet:natural_gas_us",
    "c_cans_ppi": "PCU3324313324313",
    "c_bottles_ppi": "PCU3261603261600",
}
PRIMARY_STAGE1_DRIVERS = ["c_hfcs42", "c_aluminium", "c_oil"]
STAGE1_START = pd.Timestamp("1994-01-01")     # deviation of 2026-11-30 (was 1990-01)


def spliced_hfcs55(wide_raw: pd.DataFrame) -> tuple[pd.Series, float | None]:
    """HFCS-55 as pre-specified: list price 2000-01..2016-12 rescaled by the mean
    spot/list ratio over the 12 overlapping months of 2017; spot price from 2017-01."""
    if "ers:hfcs55_list" not in wide_raw or "ers:hfcs55_spot" not in wide_raw:
        return pd.Series(dtype=float), None
    lst, spot = wide_raw["ers:hfcs55_list"], wide_raw["ers:hfcs55_spot"]
    ov = (wide_raw.index >= "2017-01-01") & (wide_raw.index <= "2017-12-01")
    ratio = (spot[ov] / lst[ov]).dropna()
    if len(ratio) != 12:
        return pd.Series(dtype=float), None
    k = float(ratio.mean())
    out = pd.Series(np.nan, index=wide_raw.index)
    early = (wide_raw.index < "2017-01-01")
    out[early] = lst[early] * k
    out[~early] = spot[~early]
    return out, k


def price_chain(prices: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Monthly wide table: levels (100 ln), monthly changes, positive and negative parts.

    Sign convention (analysis plan section 2): pos = max(d, 0) >= 0, neg = min(d, 0) <= 0.
    A change is missing whenever either month is missing; missing months are never filled.
    """
    wide_raw = prices.pivot(index="period", columns="series_id", values="value").sort_index()
    full = pd.date_range(wide_raw.index.min(), wide_raw.index.max(), freq="MS")
    wide_raw = wide_raw.reindex(full)
    out = pd.DataFrame(index=full)
    out.index.name = "period"
    info = {"missing_series": []}
    for name, sid in {**OUTCOMES, **DRIVERS}.items():
        if sid not in wide_raw:
            info["missing_series"].append(sid)
            out[name] = np.nan
            continue
        v = wide_raw[sid]
        if (v <= 0).any():
            raise ValueError(f"{sid}: non-positive value, cannot take logs")
        out[name] = 100 * np.log(v)
    s55, k = spliced_hfcs55(wide_raw)
    out["c_hfcs55_spliced"] = 100 * np.log(s55) if not s55.empty else np.nan
    info["hfcs55_splice_ratio"] = k
    # Preliminary flag: any primary BLS input preliminary in that month
    prelim = prices[prices["preliminary"]].groupby("period").size()
    out["any_preliminary"] = out.index.isin(prelim.index)
    for col in [c for c in out.columns if c.startswith(("y_", "c_", "z_"))]:
        d = out[col] - out[col].shift(1)          # NaN if either month missing
        out["d_" + col] = d
        out["pos_" + col] = d.clip(lower=0)
        out["neg_" + col] = d.clip(upper=0)
    out["month"] = out.index.month
    out["in_stage1_primary"] = out.index >= STAGE1_START
    first_cpi = out["y_cpi"].first_valid_index()
    out["in_stage2_primary"] = out.index >= first_cpi if first_cpi is not None else False
    out["covid_window"] = (out.index >= "2020-03-01") & (out.index <= "2021-06-01")
    out["inflation_2021_23"] = (out.index >= "2021-01-01") & (out.index <= "2023-12-01")
    return out.reset_index(), info


def firm_panel(firms: pd.DataFrame) -> pd.DataFrame:
    """Firm-quarter panel with gross margin and the flags the analysis plan needs."""
    f = firms.copy()
    cost_based = f["revenue"] - f["cost_of_revenue"]
    f["gross_profit"] = cost_based.where(f["cost_of_revenue"].notna(), f["gross_profit_reported"])
    f["gp_source"] = np.where(f["cost_of_revenue"].notna(), "revenue_minus_cost",
                              np.where(f["gross_profit_reported"].notna(), "reported_gross_profit", "missing"))
    f["gross_margin"] = 100 * f["gross_profit"] / f["revenue"]
    end = pd.to_datetime(f["period_end"])
    mid = pd.to_datetime(f["period_start"]) + (end - pd.to_datetime(f["period_start"])) / 2
    f["calendar_quarter"] = mid.dt.to_period("Q").astype(str)
    qend = end.dt.to_period("Q").dt.end_time.dt.normalize()
    qprev = (end.dt.to_period("Q") - 1).dt.end_time.dt.normalize()
    f["off_calendar"] = ~(((qend - end).dt.days.abs() <= 20) | ((end - qprev).dt.days.abs() <= 20))
    f["ko_refranchising"] = (f["ticker"] == "KO") & (end >= "2015-01-01") & (end <= "2019-12-31")
    f["revenue_includes_taxes"] = f["revenue_tag"].astype(str).str.contains("IncludingAssessedTax")
    f["company_wide_not_segment"] = f["ticker"].isin(["PEP", "KDP"])
    first_q = f.groupby(["unit_id", "vintage"])["period_end"].transform("min")
    f["partial_first_quarter"] = f["unit_id"].isin(["KDP"]) & (f["period_end"] == first_q)
    return f.sort_values(["vintage", "unit_id", "period_end"]).reset_index(drop=True)
