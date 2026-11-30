"""Silver layer: cleaned, standardised tables built ONLY from Bronze files.

No network access happens here. Every row carries the hash of the raw file it
came from, so any number can be traced back to a downloaded file.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd

from .sources import bls, ers, pinksheet, sec

# ---------------------------------------------------------------- prices -----

PRICE_COLUMNS = ["series_id", "source", "period", "value", "units", "preliminary",
                 "footnote", "raw_file", "raw_sha256", "retrieved_utc"]


def _meta(path: Path) -> dict:
    m = path.with_suffix(path.suffix + ".meta.json")
    return json.loads(m.read_text(encoding="utf-8")) if m.exists() else {"sha256": None, "retrieved_utc": None}


def bls_prices(raw: Path, registry: dict) -> tuple[pd.DataFrame, list[str]]:
    """All BLS observations from data/raw/bls/*.json.

    If the audit ran several times, the same month can appear in more than one
    file. The most recently retrieved value wins (BLS revises recent months),
    and every value change is reported in the returned notes.
    """
    units = {e["id"]: e.get("units") for e in registry["price_series"] if e["source"] == "bls"}
    frames = []
    for f in sorted(p for p in (raw / "bls").glob("bls_*.json") if not p.name.endswith(".meta.json")):
        meta = _meta(f)
        parsed = bls.parse_response(json.loads(f.read_text(encoding="utf-8")))
        for sid, obs in parsed.items():
            for o in obs:
                frames.append({"series_id": sid, "source": "BLS", "period": o["period"], "value": o["value"],
                               "units": units.get(sid), "footnote": o["footnotes"],
                               "preliminary": "preliminary" in o["footnotes"].lower(),
                               "raw_file": f.name, "raw_sha256": meta["sha256"],
                               "retrieved_utc": meta["retrieved_utc"]})
    df = pd.DataFrame(frames, columns=PRICE_COLUMNS)
    notes = []
    if df.empty:
        return df, ["No BLS files found in data/raw/bls. Run the audit first."]
    df = df.sort_values(["series_id", "period", "retrieved_utc"])
    dup = df[df.duplicated(["series_id", "period"], keep=False)]
    if not dup.empty:
        changed = dup.groupby(["series_id", "period"])["value"].nunique(dropna=False)
        for (sid, per), n in changed[changed > 1].items():
            notes.append(f"BLS {sid} {per}: value differs between downloads; latest retrieval kept")
    df = df.drop_duplicates(["series_id", "period"], keep="last")
    return df, notes


def pinksheet_prices(raw: Path, registry: dict) -> tuple[pd.DataFrame, list[str]]:
    c = registry["commodities"]
    path = raw / "pinksheet" / "CMO-Historical-Data-Monthly.xlsx"
    if not path.exists():
        return pd.DataFrame(columns=PRICE_COLUMNS), ["Pink Sheet workbook not found. Run the audit first."]
    meta = _meta(path)
    wide, report = pinksheet.parse_monthly(path, c["columns"])
    rows, notes = [], []
    for short, rep in report.items():
        if not rep["found"]:
            notes.append(f"Pink Sheet column '{rep['label']}' not found")
            continue
        for per, v in wide[short].items():
            rows.append({"series_id": f"pinksheet:{short}", "source": "World Bank Pink Sheet",
                         "period": str(per), "value": None if pd.isna(v) else float(v),
                         "units": str(rep["units"]), "preliminary": False, "footnote": "",
                         "raw_file": path.name, "raw_sha256": meta["sha256"],
                         "retrieved_utc": meta["retrieved_utc"]})
    return pd.DataFrame(rows, columns=PRICE_COLUMNS), notes


ERS_PICK = {  # registry id -> Attribute_desc to keep when a table has several price concepts
    "ers:hfcs42": {"Spot price (delivered)": "ers:hfcs42"},
    "ers:hfcs55": {"List price": "ers:hfcs55_list", "Spot price (delivered)": "ers:hfcs55_spot"},
}


def ers_prices(raw: Path, registry: dict) -> tuple[pd.DataFrame, list[str]]:
    item = next((i for i in registry.get("inspect_files", []) if i["id"] == "ers_sugar_corn_sweetener_prices"), None)
    path = raw / "inspect" / "ers_sugar_corn_sweetener_prices.csv"
    if item is None or not path.exists():
        return pd.DataFrame(columns=PRICE_COLUMNS), ["USDA ERS file not found. Run the audit first."]
    meta = _meta(path)
    df = pd.read_csv(path, dtype=str, encoding_errors="replace")
    rows, notes = [], []
    for spec in item.get("series", []):
        found = ers.monthly_series(df, spec["table"], spec["commodity"])
        for label, s in found.items():
            comm, attr, unit = label.split(" | ")
            pick = ERS_PICK.get(spec["id"])
            if pick is not None and attr not in pick:
                continue
            sid = pick[attr] if pick else spec["id"]
            if pick is None and len(found) > 1:
                notes.append(f"ERS {spec['id']}: {len(found)} price concepts; '{attr}' kept as {sid}_{len(rows)}")
                sid = f"{spec['id']}_{attr}"
            for per, v in s.items():
                rows.append({"series_id": sid, "source": "USDA ERS", "period": str(per),
                             "value": None if pd.isna(v) else float(v), "units": unit,
                             "preliminary": False, "footnote": attr, "raw_file": path.name,
                             "raw_sha256": meta["sha256"], "retrieved_utc": meta["retrieved_utc"]})
    return pd.DataFrame(rows, columns=PRICE_COLUMNS), notes


def prices_long(raw: Path, registry: dict) -> tuple[pd.DataFrame, list[str]]:
    parts, notes = [], []
    for fn in (bls_prices, pinksheet_prices, ers_prices):
        d, n = fn(raw, registry)
        parts.append(d)
        notes += n
    df = pd.concat([p for p in parts if not p.empty], ignore_index=True) if any(not p.empty for p in parts) \
        else pd.DataFrame(columns=PRICE_COLUMNS)
    if not df.empty:
        df["period"] = pd.PeriodIndex(df["period"], freq="M").to_timestamp()
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
        df["preliminary"] = df["preliminary"].astype(bool)
    return df.sort_values(["series_id", "period"]).reset_index(drop=True), notes


# ----------------------------------------------------------------- firms -----

QUARTER_DAYS, YEAR_DAYS = sec.QUARTER_DAYS, sec.YEAR_DAYS


def _days(a: str, b: str) -> int:
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def concept_facts(facts: dict, taxonomy: str, tags: list[str], filed_before: str | None = None) -> pd.DataFrame:
    """Every duration fact for a concept, ALL filings kept (vintages), with tag priority.

    For each period the highest-priority tag is kept (same rule as the audit).
    Within that tag, all filings are kept so first-filed and latest-filed values
    can both be read.
    """
    tax = facts.get("facts", {}).get(taxonomy, {})
    rows = []
    for rank, tag in enumerate(tags):
        for unit, obs in tax.get(tag, {}).get("units", {}).items():
            for o in obs:
                if "start" not in o or o.get("form", "").split("/")[0] not in {"10-Q", "10-K", "20-F", "6-K"}:
                    continue
                if filed_before and o.get("filed", "9999") >= filed_before:
                    continue
                d = _days(o["start"], o["end"])
                kind = "Q" if QUARTER_DAYS[0] <= d <= QUARTER_DAYS[1] else "FY" if YEAR_DAYS[0] <= d <= YEAR_DAYS[1] else None
                if kind:
                    rows.append({"start": o["start"], "end": o["end"], "kind": kind, "val": float(o["val"]),
                                 "filed": o.get("filed"), "accn": o.get("accn"), "form": o.get("form"),
                                 "tag": tag, "rank": rank, "unit": unit})
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    best = df.groupby(["start", "end"])["rank"].transform("min")
    return df[df["rank"] == best].reset_index(drop=True)


def resolve_same_end(df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    """One period per (kind, end date).

    Different filings sometimes label the same quarter with slightly different
    start dates (52/53-week fiscal calendars, restated comparatives). For each
    end date, keep the start date reported in the most filings; on a tie, the
    one whose length is closest to 91 days (quarter) or 364 days (year).
    Every conflict is returned so it can be reported, with whether the values differ.
    """
    if df.empty:
        return df, []
    keep, conflicts = [], []
    for (kind, end), g in df.groupby(["kind", "end"]):
        starts = g.groupby("start").agg(n=("val", "size"), vals=("val", lambda v: sorted(set(v))))
        if len(starts) == 1:
            keep.append(g)
            continue
        target = 91 if kind == "Q" else 364
        starts["dist"] = [abs(_days(s, end) - target) for s in starts.index]
        best = starts.sort_values(["n", "dist"], ascending=[False, True]).index[0]
        keep.append(g[g["start"] == best])
        conflicts.append({"kind": kind, "end": end, "kept_start": best,
                          "other_starts": [s for s in starts.index if s != best],
                          "values_differ": len({v for vs in starts["vals"] for v in vs}) > 1})
    return pd.concat(keep, ignore_index=True), conflicts


def pick_vintage(df: pd.DataFrame, vintage: str) -> pd.DataFrame:
    """One value per (start, end): 'first' = earliest filing, 'latest' = most recent."""
    if df.empty:
        return df
    df = df.sort_values(["start", "end", "filed", "accn"])
    keep = "first" if vintage == "first" else "last"
    return df.drop_duplicates(["start", "end"], keep=keep)


def quarters_with_q4(df: pd.DataFrame) -> pd.DataFrame:
    """Reported quarters plus Q4 derived as FY minus the three quarters inside it."""
    if df.empty:
        return pd.DataFrame(columns=["start", "end", "val", "derived", "tag", "filed"])
    q = df[df.kind == "Q"][["start", "end", "val", "tag", "filed"]].assign(derived=False)
    out = [q]
    for _, fy in df[df.kind == "FY"].iterrows():
        if fy["end"] in set(q["end"]):
            continue
        inside = q[(q["start"] >= fy["start"]) & (q["end"] < fy["end"])]
        if len(inside) == 3:
            last_end = inside["end"].max()
            start = (date.fromisoformat(last_end) + pd.Timedelta(days=1)).isoformat()[:10]
            out.append(pd.DataFrame([{"start": start, "end": fy["end"], "val": fy["val"] - inside["val"].sum(),
                                      "tag": fy["tag"], "filed": fy["filed"], "derived": True}]))
    return pd.concat(out, ignore_index=True).sort_values("end").reset_index(drop=True)


def firm_quarters(raw: Path, registry: dict, ciks: dict[str, int]) -> tuple[pd.DataFrame, list[str]]:
    """Quarterly revenue, cost of revenue and gross profit for each firm unit and vintage."""
    rows, notes = [], []
    for u in registry["companies"]["universe"]:
        t = u["ticker"]
        if "20-F" in u.get("filer", ""):
            notes.append(f"{t}: annual 20-F filer, kept out of the quarterly panel")
            continue
        cik = ciks.get(t)
        path = raw / "sec" / f"companyfacts_{cik:010d}.json" if cik else None
        if not path or not path.exists():
            notes.append(f"{t}: companyfacts file not found")
            continue
        facts = json.loads(path.read_text(encoding="utf-8"))
        sha = _meta(path)["sha256"]
        units = u.get("units") or [{"unit_id": t}]
        for unit in units:
            fb = unit.get("filed_before")
            rev, c1 = resolve_same_end(concept_facts(facts, "us-gaap", sec.REVENUE_TAGS, fb))
            cost, c2 = resolve_same_end(concept_facts(facts, "us-gaap", sec.COST_TAGS, fb))
            gp, c3 = resolve_same_end(concept_facts(facts, "us-gaap", sec.GROSS_TAGS, fb))
            for label, cs in (("revenue", c1), ("cost", c2), ("gross profit", c3)):
                if cs:
                    diff = sum(c["values_differ"] for c in cs)
                    notes.append(f"{unit['unit_id']} {label}: {len(cs)} period end date(s) reported with more than one "
                                 f"start date; kept the most-reported start ({diff} with differing values). "
                                 f"Examples: {', '.join(c['end'] for c in cs[:4])}")
            for vintage in ("latest", "first"):
                R = quarters_with_q4(pick_vintage(rev, vintage)).rename(columns={"val": "revenue", "tag": "revenue_tag", "filed": "revenue_filed", "derived": "rev_derived"})
                C = quarters_with_q4(pick_vintage(cost, vintage)).rename(columns={"val": "cost_of_revenue", "tag": "cost_tag", "filed": "cost_filed", "derived": "cost_derived"})
                G = quarters_with_q4(pick_vintage(gp, vintage)).rename(columns={"val": "gross_profit_reported", "tag": "gp_tag", "filed": "gp_filed", "derived": "gp_derived"})
                if R.empty:
                    continue
                C = C.rename(columns={"start": "cost_start"})
                G = G.rename(columns={"start": "gp_start"})
                m = R.merge(C, on="end", how="left").merge(G, on="end", how="left")
                m["period_mismatch"] = (m["cost_start"].notna() & (m["cost_start"] != m["start"])) | \
                                       (m["gp_start"].notna() & (m["gp_start"] != m["start"]))
                lo, hi = unit.get("period_end_from", "0000"), unit.get("period_end_to", "9999")
                m = m[(m["end"] >= lo) & (m["end"] <= hi)]
                listed = u.get("listed_on")
                if listed:
                    dropped = int((m["end"] < listed).sum())
                    m = m[m["end"] >= listed]
                    if dropped and vintage == "latest":
                        notes.append(f"{t}: {dropped} quarter(s) ending before listing on {listed} dropped")
                for _, r in m.iterrows():
                    rows.append({"ticker": t, "unit_id": unit["unit_id"], "class": u["class"], "cik": cik,
                                 "vintage": vintage, "period_start": r["start"], "period_end": r["end"],
                                 "revenue": r["revenue"], "cost_of_revenue": r.get("cost_of_revenue"),
                                 "gross_profit_reported": r.get("gross_profit_reported"),
                                 "revenue_tag": r["revenue_tag"], "cost_tag": r.get("cost_tag"),
                                 "derived_q4": bool(r["rev_derived"] or (r.get("cost_derived") is True)),
                                 "period_mismatch": bool(r["period_mismatch"]),
                                 "revenue_filed": r["revenue_filed"], "raw_sha256": sha})
    cols = ["ticker", "unit_id", "class", "cik", "vintage", "period_start", "period_end", "revenue",
            "cost_of_revenue", "gross_profit_reported", "revenue_tag", "cost_tag", "derived_q4", "period_mismatch",
            "revenue_filed", "raw_sha256"]
    df = pd.DataFrame(rows, columns=cols)
    return df, notes
