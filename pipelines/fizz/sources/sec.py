"""SEC EDGAR XBRL company facts.

Eligibility is decided by a documented rule, applied to the downloaded data:
a firm enters the core panel if it has at least `min_quarters` distinct fiscal
quarters with both revenue and (cost of revenue or gross profit) reported as
~3-month duration facts in 10-Q/10-K filings, or derivable for Q4 as
annual minus the three reported quarters of the same fiscal year.
"""
from __future__ import annotations

import json
from collections import defaultdict
from datetime import date

from ..net import PoliteClient

# Tag fallbacks, in order of preference. Recorded per firm in the audit output.
REVENUE_TAGS = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                "SalesRevenueNet", "SalesRevenueGoodsNet",
                # Includes excise-type taxes collected from customers (used by COCO). Lowest
                # priority, and flagged in the audit because the definition differs slightly.
                "RevenueFromContractWithCustomerIncludingAssessedTax"]
COST_TAGS = ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"]
GROSS_TAGS = ["GrossProfit"]
IFRS_REVENUE = ["Revenue"]
IFRS_COST = ["CostOfSales"]
IFRS_GROSS = ["GrossProfit"]
QUARTER_DAYS = (80, 100)
YEAR_DAYS = (350, 380)


def resolve_ciks(client: PoliteClient, url: str, tickers: list[str]) -> dict[str, int]:
    f = client.fetch(url, "sec", "company_tickers.json")
    data = json.loads(f.path.read_text(encoding="utf-8"))
    by_ticker = {v["ticker"].upper(): int(v["cik_str"]) for v in data.values()}
    return {t: by_ticker.get(t.upper()) for t in tickers}


def _days(a: str, b: str) -> int:
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def duration_facts(facts: dict, taxonomy: str, tags: list[str]) -> tuple[str | None, list[dict]]:
    """Duration facts combined across ALL tags in `tags`.

    Firms switch tags over time (e.g. SalesRevenueNet -> Revenues around the
    2018 revenue-recognition change), so using only the first tag found would
    silently drop whole years. For each (start, end) period, the fact from the
    earliest tag in preference order wins. Returns ("tagA+tagB", rows), with
    tags listed in preference order, or (None, []).
    """
    tax = facts.get("facts", {}).get(taxonomy, {})
    chosen: dict[tuple[str, str], dict] = {}
    used: list[str] = []
    for tag in tags:
        units = tax.get(tag, {}).get("units", {})
        added = False
        for unit, obs in units.items():
            for o in obs:
                if "start" in o and o.get("form", "").split("/")[0] in {"10-Q", "10-K", "20-F", "6-K", "40-F"}:
                    key = (o["start"], o["end"])
                    if key not in chosen:
                        chosen[key] = {**o, "unit": unit, "tag": tag}
                        added = True
        if added:
            used.append(tag)
    return ("+".join(used) if used else None), list(chosen.values())


def quarter_set(rows: list[dict]) -> tuple[set[str], set[str]]:
    """Return (directly reported quarters, quarters derivable as Q4 = FY - Q1..Q3).

    Quarters are keyed by period end date (YYYY-MM-DD), so fiscal calendars that
    end in odd months (e.g. National Beverage) are handled without relabelling.
    """
    q_ends, fy = set(), {}
    q_by_end = {}
    for o in rows:
        d = _days(o["start"], o["end"])
        if QUARTER_DAYS[0] <= d <= QUARTER_DAYS[1]:
            q_ends.add(o["end"])
            q_by_end[o["end"]] = o["start"]
        elif YEAR_DAYS[0] <= d <= YEAR_DAYS[1]:
            fy[o["end"]] = o["start"]
    derived = set()
    for end, start in fy.items():
        if end in q_ends:
            continue
        inside = [e for e, s in q_by_end.items() if s >= start and e < end]
        if len(inside) == 3:
            derived.add(end)
    return q_ends, derived


def firm_coverage(facts: dict, ifrs: bool = False) -> dict:
    tax = "ifrs-full" if ifrs else "us-gaap"
    rev_tag, rev = duration_facts(facts, tax, IFRS_REVENUE if ifrs else REVENUE_TAGS)
    cost_tag, cost = duration_facts(facts, tax, IFRS_COST if ifrs else COST_TAGS)
    gp_tag, gp = duration_facts(facts, tax, IFRS_GROSS if ifrs else GROSS_TAGS)
    rq, rd = quarter_set(rev)
    cq, cd = quarter_set(cost)
    gq, gd = quarter_set(gp)
    usable = (rq | rd) & ((cq | cd) | (gq | gd))
    ends = sorted(usable)
    return {
        "revenue_tag": rev_tag, "cost_tag": cost_tag, "gross_profit_tag": gp_tag,
        "quarters_direct": len(rq & ((cq | gq))),
        "quarters_usable": len(usable),
        "first_quarter_end": ends[0] if ends else None,
        "last_quarter_end": ends[-1] if ends else None,
        "annual_revenue_facts": len({o["end"] for o in rev if YEAR_DAYS[0] <= _days(o["start"], o["end"]) <= YEAR_DAYS[1]}),
        "currencies": sorted({o["unit"] for o in rev}),
    }
