"""Ingredient Intelligence: descriptive data on the inputs behind a soft drink (website extension, not a new test).

Builds website/public/data/results/ingredients.json from the Silver price table and research/ingredients.yaml:
original units and values for every monthly price series of an input, how often each changes, which months are
missing inside its range, the HFCS-55 splice, and the profile text with its sources. Nothing is estimated here.
Indexing to a chosen base month is done in the browser from these original values.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import yaml

from .net import ROOT

SILVER = ROOT / "data" / "silver" / "prices_monthly_long.parquet"
PROFILES = ROOT / "research" / "ingredients.yaml"


def _series(d: pd.DataFrame, sid: str) -> pd.DataFrame:
    s = d[d.series_id == sid].sort_values("period")
    return s[["period", "value", "preliminary"]].copy()


def describe(s: pd.DataFrame) -> dict:
    """Range, observed and missing months, and how often the price changes between consecutive observed months."""
    if s.empty:
        return {}
    full = pd.date_range(s.period.min(), s.period.max(), freq="MS")
    obs = s.dropna(subset=["value"]).set_index("period").value
    missing = [str(p.date())[:7] for p in full if p not in obs.index]
    ch = obs.diff()
    consecutive = obs.index.to_series().diff().dt.days.le(31)
    ch = ch[consecutive]
    return {"first": str(obs.index.min().date())[:7], "last": str(obs.index.max().date())[:7], "months_observed": int(len(obs)),
            "months_missing": missing, "changes": int((ch.abs() > 1e-12).sum()), "comparisons": int(len(ch)),
            "share_changed": round(float((ch.abs() > 1e-12).mean()), 4) if len(ch) else None,
            "preliminary_months": [str(p.date())[:7] for p in s[s.preliminary].period]}


def splice_hfcs55(d: pd.DataFrame) -> dict:
    """The pre-specified HFCS-55 splice (gold.spliced_hfcs55): list prices before 2017 times the mean 2017 spot/list ratio."""
    w = d[d.series_id.isin(["ers:hfcs55_list", "ers:hfcs55_spot"])].pivot(index="period", columns="series_id", values="value")
    ov = w.loc["2017-01-01":"2017-12-01"].dropna()
    ratio = float((ov["ers:hfcs55_spot"] / ov["ers:hfcs55_list"]).mean()) if len(ov) == 12 else None
    return {"ratio": round(ratio, 6) if ratio else None, "overlap": "2017-01 to 2017-12", "list_until": "2016-12", "spot_from": "2017-01",
            "rule": "List price before 2017 multiplied by the mean 2017 spot/list ratio; spot price from 2017 (pre-specified)."}


def build() -> dict:
    prof = yaml.safe_load(PROFILES.read_text(encoding="utf-8"))
    d = pd.read_parquet(SILVER)
    units = {k: (v if isinstance(v, str) and v else "Index (base period not recorded in the registry)")
             for k, v in d.groupby("series_id").units.first().to_dict().items()}
    out_series = {}
    for ing in prof["ingredients"]:
        for s in ing["series"]:
            sid = s["id"]
            x = _series(d, sid)
            if x.empty:
                raise KeyError(f"{sid} listed in research/ingredients.yaml but not in Silver")
            out_series[sid] = {"id": sid, "label": s["label"], "units": units.get(sid, "not recorded"), "source": s["source"],
                               "note": s.get("note"), **describe(x),
                               "data": [[str(p.date())[:7], None if pd.isna(v) else round(float(v), 4)]
                                        for p, v in zip(x.period, x.value)]}
    return {"profiles": prof["ingredients"], "series": out_series, "splice_hfcs55": splice_hfcs55(d),
            "sources": prof["sources"], "label": "Descriptive evidence"}


if __name__ == "__main__":
    b = build()
    for k, v in b["series"].items():
        print(f"{k:28s} {v['first']} to {v['last']}  changed {v['share_changed']}  missing {len(v['months_missing'])}")
    print("splice", b["splice_hfcs55"])
