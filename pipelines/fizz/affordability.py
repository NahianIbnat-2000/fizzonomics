"""The Price Tag: beverage affordability (research extension, descriptive; not part of the flagship study).

Question: have soft drinks become less affordable relative to consumer purchasing power?

Inputs (all BLS, not seasonally adjusted, U.S. city average; see data/metadata/registry.yaml, module: price_tag):
  products   APU0000FN1101  all soft drinks, $ per 2 litres (from 2018-04)
             APU0000FN1102  all soft drinks in 12-packs of 12 oz cans, $ per 12 oz (354.9 ml) can (from 2018-04)
             APU0000717114  nondiet cola, $ per 2 litres (1995-07 to 2009-05, discontinued; a different product)
  earnings   CEU0500000003  average hourly earnings, all private employees (from 2006-03)
             CEU0500000008  average hourly earnings, production and nonsupervisory employees (from 1964)
  prices     CUUR0000SA0 CPI-U all items; CUUR0000SAF11 CPI-U food at home

Rules: products with different definitions are never joined; the two earnings measures are never mixed; a comparison
uses one product, one earnings measure and one price index throughout. Average hourly earnings describe the average
worker on private payrolls, not any particular household.

Formulas (P = price, W = hourly earnings, I = price index; 0 = earlier month, 1 = later month):
  nominal change        P1 / P0 - 1
  real price            P1 x I0 / I1          (later price in earlier-month dollars)
  real change           (P1 / I1) / (P0 / I0) - 1
  price per litre       P / litres
  minutes of work       60 x P / W
  units per hour        W / P
  wage-adjusted change  (P1 / W1) / (P0 / W0) - 1
"""
from __future__ import annotations

import pandas as pd

from .net import ROOT

SILVER = ROOT / "data" / "silver" / "prices_monthly_long.parquet"
ML_PER_OZ = 29.5735

PRODUCTS = {
    "all_2l": {"series": "APU0000FN1101", "label": "All soft drinks, 2-litre bottle", "litres": 2.0, "unit": "per 2-litre bottle",
               "definition": "BLS average price of all soft drinks, cost per 2 litres (67.6 oz)."},
    "can_12oz": {"series": "APU0000FN1102", "label": "All soft drinks, 12 oz can (from 12-packs)", "litres": 12 * ML_PER_OZ / 1000,
                 "unit": "per 12 oz can", "definition": "BLS average price of all soft drinks sold in 12 oz cans in 12-packs, cost per 12 oz (354.9 ml). A 12-pack is 12 times this price."},
    "cola_2l_hist": {"series": "APU0000717114", "label": "Nondiet cola, 2-litre bottle (1995 to 2009)", "litres": 2.0, "unit": "per 2-litre bottle",
                     "definition": "BLS average price of nondiet cola, cost per 2 litres; discontinued after May 2009. Not comparable with the all-soft-drinks series."},
}
EARNINGS = {
    "ahe_all": {"series": "CEU0500000003", "label": "Average hourly earnings, all private employees",
                "definition": "BLS Current Employment Statistics, total private, not seasonally adjusted; gross pay including overtime, excluding benefits."},
    "ahe_pns": {"series": "CEU0500000008", "label": "Average hourly earnings, production and nonsupervisory employees",
                "definition": "BLS Current Employment Statistics, total private, not seasonally adjusted; about four fifths of private payroll employment."},
}
INDEXES = {
    "cpi_all": {"series": "CUUR0000SA0", "label": "CPI-U, all items"},
    "cpi_food_home": {"series": "CUUR0000SAF11", "label": "CPI-U, food at home"},
}


def _monthly(d: pd.DataFrame, sid: str) -> dict[str, float]:
    s = d[(d.series_id == sid)].dropna(subset=["value"]).sort_values("period")
    return {str(p.date())[:7]: round(float(v), 4) for p, v in zip(s.period, s.value)}


def build() -> dict:
    d = pd.read_parquet(SILVER)
    out = {"label": "Descriptive evidence", "products": {}, "earnings": {}, "indexes": {}, "missing_series": []}
    for group, spec in (("products", PRODUCTS), ("earnings", EARNINGS), ("indexes", INDEXES)):
        for key, meta in spec.items():
            data = _monthly(d, meta["series"])
            if not data:
                out["missing_series"].append(meta["series"])
            out[group][key] = meta | {"data": data, "first": min(data) if data else None, "last": max(data) if data else None}
    out["ready"] = {"prices": bool(out["products"]["all_2l"]["data"]) and bool(out["indexes"]["cpi_all"]["data"]),
                    "earnings": any(v["data"] for v in out["earnings"].values())}
    return out


def receipt(p0: float, p1: float, i0: float | None = None, i1: float | None = None, w0: float | None = None,
            w1: float | None = None, litres: float | None = None) -> dict:
    """Reference implementation of the Economic Receipt (the website computes the same in the browser)."""
    r = {"nominal_change": p1 / p0 - 1, "nominal_diff": p1 - p0}
    if i0 and i1:
        r |= {"real_price_1_in_0_dollars": p1 * i0 / i1, "real_change": (p1 / i1) / (p0 / i0) - 1}
    if w0 and w1:
        r |= {"minutes_0": 60 * p0 / w0, "minutes_1": 60 * p1 / w1, "units_per_hour_0": w0 / p0, "units_per_hour_1": w1 / p1,
              "wage_adjusted_change": (p1 / w1) / (p0 / w0) - 1}
    if litres:
        r |= {"per_litre_0": p0 / litres, "per_litre_1": p1 / litres}
    return r


if __name__ == "__main__":
    b = build()
    for g in ("products", "earnings", "indexes"):
        for k, v in b[g].items():
            print(f"{g:9s} {k:14s} {v['series']:15s} {v['first']} to {v['last']}")
    print("missing:", b["missing_series"], "ready:", b["ready"])
