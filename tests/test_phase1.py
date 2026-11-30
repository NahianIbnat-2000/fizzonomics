"""Offline tests for the Phase 1 audit parsers.

All inputs here are tiny hand-made fixtures that mimic each source's file
format. They exist only to test parsing logic and are never used as data.
"""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipelines"))

from fizz.coverage import monthly_coverage  # noqa: E402
from fizz.sources import bls, pinksheet, sec  # noqa: E402


# ---------- coverage ----------
def test_coverage_counts_nan_and_absent_months_as_gaps():
    idx = pd.PeriodIndex(["2020-01", "2020-02", "2020-04", "2020-05"], freq="M")
    s = pd.Series([1.0, None, 3.0, 4.0], index=idx)
    cov = monthly_coverage(s)
    assert cov["n_obs"] == 3
    assert cov["first"] == "2020-01" and cov["last"] == "2020-05"
    assert cov["missing_months"] == ["2020-02", "2020-03"]
    assert cov["longest_gap"] == 2


def test_coverage_rejects_duplicate_months():
    idx = pd.PeriodIndex(["2020-01", "2020-01"], freq="M")
    with pytest.raises(ValueError):
        monthly_coverage(pd.Series([1.0, 2.0], index=idx))


# ---------- BLS ----------
BLS_FIXTURE = {
    "status": "REQUEST_SUCCEEDED",
    "Results": {"series": [{"seriesID": "TEST01", "data": [
        {"year": "2025", "period": "M13", "value": "100.0", "footnotes": [{}]},
        {"year": "2025", "period": "M11", "value": "101.5", "footnotes": [{}]},
        {"year": "2025", "period": "M10", "value": "-", "footnotes": [{"text": "Data unavailable"}]},
        {"year": "2025", "period": "M09", "value": "1,000.2", "footnotes": [{}]},
    ]}]},
}


def test_bls_parse_drops_annual_keeps_missing_as_none():
    out = bls.parse_response(BLS_FIXTURE)["TEST01"]
    periods = {o["period"]: o for o in out}
    assert "2025-13" not in periods
    assert periods["2025-10"]["value"] is None
    assert periods["2025-10"]["footnotes"] == "Data unavailable"
    assert periods["2025-09"]["value"] == pytest.approx(1000.2)


def test_bls_parse_raises_on_failed_request():
    with pytest.raises(RuntimeError):
        bls.parse_response({"status": "REQUEST_NOT_PROCESSED", "message": ["daily threshold"]})


def test_bls_chunks_cover_range_without_overlap():
    ch = list(bls._chunks(1926, 1950, 10))
    assert ch == [(1926, 1935), (1936, 1945), (1946, 1950)]


# ---------- Pink Sheet ----------
def _pink_fixture(path: Path):
    rows = [
        ["World Bank Commodity Price Data (The Pink Sheet)", None, None, None],
        ["monthly prices in nominal US dollars", None, None, None],
        [None, None, None, None],
        [None, "Crude oil, average", "Sugar, US", "Aluminum"],
        [None, "($/bbl)", "($/kg)", "($/mt)"],
        ["1960M01", 1.63, 0.2, ".."],
        ["1960M02", 1.63, "..", 500.0],
        ["1960M04", 1.70, 0.21, 510.0],
    ]
    with pd.ExcelWriter(path) as w:
        pd.DataFrame(rows).to_excel(w, sheet_name="Monthly Prices", header=False, index=False)


def test_pinksheet_parse_finds_header_units_and_gaps(tmp_path):
    p = tmp_path / "pink.xlsx"
    _pink_fixture(p)
    wide, rep = pinksheet.parse_monthly(p, {"oil": "Crude oil, average", "sugar_us": "Sugar, US",
                                             "aluminium": "Aluminum", "maize": "Maize"})
    assert rep["oil"]["found"] and rep["oil"]["units"] == "($/bbl)"
    assert rep["maize"]["found"] is False
    assert str(wide.index[0]) == "1960-01" and len(wide) == 3
    cov = monthly_coverage(wide["sugar_us"])
    assert cov["n_obs"] == 2 and cov["missing_months"] == ["1960-02", "1960-03"]


# ---------- SEC ----------
def _fact(start, end, val, form="10-Q"):
    return {"start": start, "end": end, "val": val, "form": form, "fy": 2024, "fp": "Q", "filed": "2025-01-01"}


SEC_FIXTURE = {"facts": {"us-gaap": {
    "RevenueFromContractWithCustomerExcludingAssessedTax": {"units": {"USD": [
        _fact("2024-01-01", "2024-03-31", 10), _fact("2024-04-01", "2024-06-30", 11),
        _fact("2024-07-01", "2024-09-30", 12), _fact("2024-01-01", "2024-12-31", 46, "10-K"),
    ]}},
    "CostOfGoodsAndServicesSold": {"units": {"USD": [
        _fact("2024-01-01", "2024-03-31", 4), _fact("2024-04-01", "2024-06-30", 5),
        _fact("2024-07-01", "2024-09-30", 5), _fact("2024-01-01", "2024-12-31", 19, "10-K"),
    ]}},
}}}


def test_sec_coverage_uses_tag_fallbacks_and_derives_q4():
    cov = sec.firm_coverage(SEC_FIXTURE)
    assert cov["revenue_tag"] == "RevenueFromContractWithCustomerExcludingAssessedTax"
    assert cov["cost_tag"] == "CostOfGoodsAndServicesSold"
    assert cov["quarters_direct"] == 3
    assert cov["quarters_usable"] == 4          # Q4 = FY minus three reported quarters
    assert cov["last_quarter_end"] == "2024-12-31"


def test_sec_coverage_combines_tags_across_a_tag_switch():
    # 2016 filed under old tags, 2024 under new ones: both years must count.
    old_rev = [_fact("2016-01-01", "2016-03-31", 9), _fact("2016-04-01", "2016-06-30", 9)]
    old_cost = [_fact("2016-01-01", "2016-03-31", 4), _fact("2016-04-01", "2016-06-30", 4)]
    facts = {"facts": {"us-gaap": {
        "Revenues": {"units": {"USD": SEC_FIXTURE["facts"]["us-gaap"][
            "RevenueFromContractWithCustomerExcludingAssessedTax"]["units"]["USD"]}},
        "SalesRevenueNet": {"units": {"USD": old_rev}},
        "CostOfGoodsAndServicesSold": SEC_FIXTURE["facts"]["us-gaap"]["CostOfGoodsAndServicesSold"],
        "CostOfGoodsSold": {"units": {"USD": old_cost}},
    }}}
    cov = sec.firm_coverage(facts)
    assert cov["revenue_tag"] == "Revenues+SalesRevenueNet"
    assert cov["cost_tag"] == "CostOfGoodsAndServicesSold+CostOfGoodsSold"
    assert cov["quarters_usable"] == 6          # 2 from 2016 + 4 from 2024
    assert cov["first_quarter_end"] == "2016-03-31"


def test_sec_preferred_tag_wins_for_same_period():
    a = [_fact("2024-01-01", "2024-03-31", 10)]
    b = [_fact("2024-01-01", "2024-03-31", 999)]
    facts = {"facts": {"us-gaap": {"Revenues": {"units": {"USD": a}},
                                   "SalesRevenueNet": {"units": {"USD": b}}}}}
    _, rows = sec.duration_facts(facts, "us-gaap", sec.REVENUE_TAGS)
    assert len(rows) == 1 and rows[0]["val"] == 10


def test_sec_coverage_handles_missing_cost_tags():
    facts = {"facts": {"us-gaap": {"Revenues": SEC_FIXTURE["facts"]["us-gaap"][
        "RevenueFromContractWithCustomerExcludingAssessedTax"]}}}
    cov = sec.firm_coverage(facts)
    assert cov["quarters_usable"] == 0 and cov["cost_tag"] is None


def test_sec_reads_including_assessed_tax_tag():
    rows = [_fact("2023-01-01", "2023-03-31", 100)]
    cost = [_fact("2023-01-01", "2023-03-31", 60)]
    facts = {"facts": {"us-gaap": {
        "RevenueFromContractWithCustomerIncludingAssessedTax": {"units": {"USD": rows}},
        "CostOfGoodsAndServicesSold": {"units": {"USD": cost}}}}}
    cov = sec.firm_coverage(facts)
    assert cov["revenue_tag"] == "RevenueFromContractWithCustomerIncludingAssessedTax"
    assert cov["quarters_usable"] == 1


def test_inspect_handles_empty_cells_and_numeric_values(tmp_path):
    import json
    import fizz.audit as A
    A.OUT = tmp_path
    f = tmp_path / "ers.csv"
    f.write_text("Series,Period,Value,\nHFCS-55 Midwest,2020-01,30.1,\n,2020-02,,\nRefined beet sugar,2020-01,40,\n", encoding="utf-8")

    class Got:
        path, sha256, retrieved_utc = f, "x", "t"

    class Client:
        def fetch(self, *a, **k):
            return Got()

    rows = A.audit_inspect(Client(), {"inspect_files": [{"id": "ers", "url": "http://h/ers.csv"}]})
    assert rows[0]["status"] == "downloaded", rows[0].get("error")
    assert rows[0]["mentions_hfcs"] is True
    assert json.loads((tmp_path / "ers_levels.json").read_text(encoding="utf-8"))["Series"][0] == "HFCS-55 Midwest"


def test_ers_monthly_series_counts_and_gaps():
    import fizz.sources.ers as ers
    rows = []
    for y, m, v in [(1994, 1, "20.1"), (1994, 2, ""), (1994, 4, "21.0")]:
        rows.append({"Table_number": "9", "Commodity_desc2": "High-fructose corn syrup (HFCS)-55 (bulk)",
                     "Attribute_desc": "Spot price", "Unit": "U.S. cents per pound (dry weight)",
                     "Year": str(y), "Year_cat": "Calendar", "Period": str(m), "Period_cat": "Month", "Value": v})
    rows.append({**rows[0], "Period_cat": "Calendar year", "Period": "1"})       # annual row ignored
    rows.append({**rows[0], "Commodity_desc2": "High-fructose corn syrup (HFCS)-42 (bulk)"})
    df = pd.DataFrame(rows)
    found = ers.monthly_series(df, "9", "HFCS)-55")
    assert len(found) == 1
    cov = monthly_coverage(next(iter(found.values())))
    assert cov["n_obs"] == 2 and cov["missing_months"] == ["1994-02", "1994-03"]


def test_ers_repeated_month_raises():
    import fizz.sources.ers as ers
    r = {"Table_number": "9", "Commodity_desc2": "HFCS)-55", "Attribute_desc": "p", "Unit": "c",
         "Year": "2000", "Year_cat": "Calendar", "Period": "1", "Period_cat": "Month", "Value": "1"}
    with pytest.raises(ValueError):
        ers.monthly_series(pd.DataFrame([r, r]), "9", "HFCS)-55")
