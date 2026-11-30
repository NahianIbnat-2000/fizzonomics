"""End-to-end test of the Silver/Gold build on a tiny synthetic Bronze folder.

Every value here is made up to exercise the code paths (gaps, preliminary
flags, KDP merger rule, listing-date rule, Q4 derivation). None of it is data.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipelines"))

import fizz.build as B  # noqa: E402
from fizz import gold  # noqa: E402


def _bls(series_vals):
    return {"status": "REQUEST_SUCCEEDED", "Results": {"series": [
        {"seriesID": sid, "data": [{"year": p[:4], "period": "M" + p[5:], "value": v,
                                     "footnotes": [{"text": n}] if n else [{}]} for p, v, n in obs]}
        for sid, obs in series_vals.items()]}}


def _write(path: Path, content, meta=True):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, (dict, list)):
        path.write_text(json.dumps(content), encoding="utf-8")
    else:
        path.write_text(content, encoding="utf-8")
    if meta:
        path.with_suffix(path.suffix + ".meta.json").write_text(
            json.dumps({"url": "test", "sha256": "f" * 64, "retrieved_utc": "2026-11-30T00:00:00+00:00"}), encoding="utf-8")


def _fact(s, e, v, filed, form="10-Q"):
    return {"start": s, "end": e, "val": v, "filed": filed, "form": form, "accn": filed}


@pytest.fixture()
def built(tmp_path, monkeypatch):
    raw = tmp_path / "raw"
    months = [f"{y}-{m:02d}" for y in (1993, 1994) for m in range(1, 13)]
    ppi = [(p, f"{100 + i}", "Preliminary." if p == "1994-12" else "") for i, p in enumerate(months)]
    cpi = [(p, "-" if p == "1994-06" else f"{50 + i/2}", "Data unavailable" if p == "1994-06" else "")
           for i, p in enumerate(months)]
    _write(raw / "bls" / "bls_1993_1994_x.json", _bls({"WPU0262": ppi, "CUUR0000SEFN01": cpi}))
    # Pink Sheet workbook
    rows = [["title", None, None, None], [None, None, None, None], [None, "Crude oil, average", "Aluminum", "Sugar, US"], [None, "($/bbl)", "($/mt)", "($/kg)"]]
    rows += [[p.replace("-", "M"), 20 + i, 1500 + i, 0.5] for i, p in enumerate(months)]
    (raw / "pinksheet").mkdir(parents=True)
    with pd.ExcelWriter(raw / "pinksheet" / "CMO-Historical-Data-Monthly.xlsx") as w:
        pd.DataFrame(rows).to_excel(w, sheet_name="Monthly Prices", header=False, index=False)
    _write(raw / "pinksheet" / "x", "", meta=False)
    (raw / "pinksheet" / "CMO-Historical-Data-Monthly.xlsx.meta.json").write_text(
        json.dumps({"sha256": "a" * 64, "retrieved_utc": "t"}), encoding="utf-8")
    # USDA ERS long file
    ers = ["Table_number,Commodity_desc2,Attribute_desc,Unit,Year,Year_cat,Period,Period_cat,Value"]
    for i, p in enumerate(months):
        ers.append(f"9,High-fructose corn syrup (HFCS)-42 (bulk),Spot price (delivered),c,{p[:4]},Calendar,{int(p[5:])},Month,{30 + i}")
    _write(raw / "inspect" / "ers_sugar_corn_sweetener_prices.csv", "\n".join(ers) + "\n")
    # SEC
    _write(raw / "sec" / "company_tickers.json", {"0": {"ticker": "KDP", "cik_str": 1418135},
                                                  "1": {"ticker": "COCO", "cik_str": 1482981}})
    kdp = {"facts": {"us-gaap": {
        "SalesRevenueNet": {"units": {"USD": [
            _fact("2018-01-01", "2018-03-31", 100, "2018-04-25"),                 # DPS, pre-merger
            _fact("2018-01-01", "2018-03-31", 999, "2019-04-25")]}},              # Maple restated: must be ignored for DPS
        "CostOfGoodsSold": {"units": {"USD": [
            _fact("2018-01-01", "2018-03-31", 40, "2018-04-25"),
            _fact("2018-01-01", "2018-03-31", 500, "2019-04-25")]}},
        "RevenueFromContractWithCustomerExcludingAssessedTax": {"units": {"USD": [
            _fact("2018-07-01", "2018-09-30", 200, "2018-11-01")]}},
        "CostOfGoodsAndServicesSold": {"units": {"USD": [
            _fact("2018-07-01", "2018-09-30", 120, "2018-11-01")]}},
    }}}
    _write(raw / "sec" / "companyfacts_0001418135.json", kdp)
    coco = {"facts": {"us-gaap": {
        "RevenueFromContractWithCustomerIncludingAssessedTax": {"units": {"USD": [
            _fact("2021-07-01", "2021-09-30", 10, "2021-11-10"),                  # before listing: dropped
            _fact("2021-10-01", "2021-12-31", 12, "2022-03-01", "10-K")]}},
        "CostOfGoodsAndServicesSold": {"units": {"USD": [
            _fact("2021-07-01", "2021-09-30", 7, "2021-11-10"),
            _fact("2021-10-01", "2021-12-31", 8, "2022-03-01", "10-K")]}},
    }}}
    _write(raw / "sec" / "companyfacts_0001482981.json", coco)

    reg = yaml.safe_load((ROOT / "data" / "metadata" / "registry.yaml").read_text(encoding="utf-8"))
    reg["companies"]["universe"] = [u for u in reg["companies"]["universe"] if u["ticker"] in ("KDP", "COCO")]
    meta = tmp_path / "meta"
    meta.mkdir()
    (meta / "registry.yaml").write_text(yaml.safe_dump(reg), encoding="utf-8")
    for name, val in {"RAW": raw, "META": meta, "SILVER": tmp_path / "silver", "GOLD": tmp_path / "gold",
                      "SITE": tmp_path / "site"}.items():
        monkeypatch.setattr(B, name, val)
    B.main()
    return tmp_path


def test_silver_prices_keep_gaps_and_flags(built):
    p = pd.read_parquet(built / "silver" / "prices_monthly_long.parquet")
    cpi = p[p.series_id == "CUUR0000SEFN01"].set_index("period")["value"]
    assert np.isnan(cpi[pd.Timestamp("1994-06-01")])                    # gap kept, not filled
    assert p[(p.series_id == "WPU0262") & p.preliminary]["period"].dt.strftime("%Y-%m").tolist() == ["1994-12"]
    assert set(p.series_id) >= {"WPU0262", "CUUR0000SEFN01", "pinksheet:aluminium", "ers:hfcs42"}


def test_gold_sign_convention_and_missing_changes(built):
    g = pd.read_parquet(built / "gold" / "price_chain_monthly.parquet").set_index("period")
    assert (g["pos_c_hfcs42"].dropna() >= 0).all() and (g["neg_c_hfcs42"].dropna() <= 0).all()
    d = g["d_y_cpi"]
    assert np.isnan(d[pd.Timestamp("1994-06-01")]) and np.isnan(d[pd.Timestamp("1994-07-01")])
    np.testing.assert_allclose((g["pos_c_oil"] + g["neg_c_oil"]).dropna(), g["d_c_oil"].dropna())
    assert not g.loc["1993-12-01", "in_stage1_primary"] and g.loc["1994-01-01", "in_stage1_primary"]


def test_kdp_dps_unit_ignores_post_merger_restatement(built):
    f = pd.read_parquet(built / "gold" / "firm_panel_quarterly.parquet")
    dps = f[(f.unit_id == "KDP_DPS") & (f.vintage == "latest")]
    assert dps["revenue"].tolist() == [100]                             # not Maple's 999
    assert dps["gross_margin"].round(1).tolist() == [60.0]
    kdp = f[(f.unit_id == "KDP") & (f.vintage == "latest")]
    assert kdp["partial_first_quarter"].tolist() == [True]


def test_coco_listing_rule_and_tax_flag(built):
    f = pd.read_parquet(built / "gold" / "firm_panel_quarterly.parquet")
    c = f[(f.ticker == "COCO") & (f.vintage == "latest")]
    assert c["period_end"].tolist() == ["2021-12-31"]
    assert c["revenue_includes_taxes"].all()


def test_site_json_has_counts_not_results(built):
    s = json.loads((built / "site" / "site-stats.json").read_text(encoding="utf-8"))
    from fizz.export_site import count_specifications
    # a count read from the estimation output files, never typed in
    assert s["models_estimated"] == count_specifications() and s["companies_in_panel"] == 2
    d = json.loads((built / "site" / "datasets.json").read_text(encoding="utf-8"))
    cpi = next(x for x in d if x["id"] == "CUUR0000SEFN01")
    assert cpi["n_missing"] == 1 and cpi["download_allowed"] is True
    assert "value" not in cpi


def test_hfcs55_splice_rule():
    idx = pd.date_range("2016-01-01", "2018-12-01", freq="MS")
    w = pd.DataFrame(index=idx)
    w["ers:hfcs55_list"] = np.where(idx <= "2017-12-01", 20.0, np.nan)
    w["ers:hfcs55_spot"] = np.where(idx >= "2017-01-01", 30.0, np.nan)
    s, k = gold.spliced_hfcs55(w)
    assert k == pytest.approx(1.5)
    assert s["2016-06-01"] == pytest.approx(30.0) and s["2018-06-01"] == pytest.approx(30.0)


def test_same_end_different_start_keeps_one_quarter():
    from fizz import silver
    facts = {"facts": {"us-gaap": {
        "Revenues": {"units": {"USD": [
            _fact("2010-07-03", "2010-10-01", 100, "2010-11-01"),
            _fact("2010-07-03", "2010-10-01", 100, "2011-11-01"),
            _fact("2010-07-02", "2010-10-01", 100, "2012-11-01")]}},   # odd start, one filing only
        "CostOfGoodsSold": {"units": {"USD": [
            _fact("2010-07-02", "2010-10-01", 40, "2010-11-01")]}}}}}
    rev, conflicts = silver.resolve_same_end(silver.concept_facts(facts, "us-gaap", ["Revenues"]))
    assert set(rev["start"]) == {"2010-07-03"}
    assert conflicts[0]["kept_start"] == "2010-07-03" and conflicts[0]["values_differ"] is False


def test_firm_quarters_merge_on_end_and_flag_mismatch(tmp_path):
    from fizz import silver
    facts = {"facts": {"us-gaap": {
        "Revenues": {"units": {"USD": [_fact("2010-07-03", "2010-10-01", 100, "2010-11-01")]}},
        "CostOfGoodsSold": {"units": {"USD": [_fact("2010-07-02", "2010-10-01", 40, "2010-11-01")]}}}}}
    raw = tmp_path / "raw"
    _write(raw / "sec" / "companyfacts_0000021344.json", facts)
    reg = {"companies": {"universe": [{"ticker": "KO", "class": "brand_owner"}]}}
    df, _ = silver.firm_quarters(raw, reg, {"KO": 21344})
    latest = df[df.vintage == "latest"]
    assert len(latest) == 1
    assert latest["cost_of_revenue"].iloc[0] == 40 and bool(latest["period_mismatch"].iloc[0])
