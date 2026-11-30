"""BLS Public Data API (v2 with a free key, v1 without).

Downloads directly from BLS, never through FRED: FRED's terms prohibit
storing, caching or redistributing its content.

Limits used here: v2 with key = 20 years and 50 series per request;
v1 without key = 10 years and 25 series per request (and a small daily quota).
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import date

import pandas as pd

from ..net import PoliteClient

V1 = "https://api.bls.gov/publicAPI/v1/timeseries/data/"
V2 = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
MISSING_MARKERS = {"-", "", "(NA)", "NA"}


def _chunks(first_year: int, last_year: int, width: int):
    y = first_year
    while y <= last_year:
        yield y, min(y + width - 1, last_year)
        y += width


def parse_response(payload: dict) -> dict[str, list[dict]]:
    """Return {series_id: [{"period": "1990-01", "value": float|None, "footnotes": str}]}.

    Annual averages (M13) are dropped. Values BLS marks as unavailable are kept
    as None so they show up as gaps instead of disappearing.
    """
    if payload.get("status") != "REQUEST_SUCCEEDED":
        raise RuntimeError(f"BLS request failed: {payload.get('status')} {payload.get('message')}")
    out: dict[str, list[dict]] = {}
    for s in payload["Results"]["series"]:
        rows = []
        for d in s.get("data", []):
            per = d["period"]
            if not (per.startswith("M") and per != "M13"):
                continue
            raw = str(d.get("value", "")).strip()
            val = None if raw in MISSING_MARKERS else float(raw.replace(",", ""))
            notes = "; ".join(f.get("text", "") for f in d.get("footnotes", []) if f and f.get("text"))
            rows.append({"period": f"{d['year']}-{per[1:]}", "value": val, "footnotes": notes})
        out[s["seriesID"]] = rows
    return out


def fetch_series(client: PoliteClient, series_ids: list[str], first_year: int,
                 last_year: int | None = None) -> tuple[pd.DataFrame, list[dict]]:
    """Download monthly observations for `series_ids`. Returns (long frame, provenance list)."""
    last_year = last_year or date.today().year
    key = os.environ.get("BLS_API_KEY")
    url, width, max_series = (V2, 20, 50) if key else (V1, 10, 25)
    rows, prov = [], []
    for i in range(0, len(series_ids), max_series):
        batch = series_ids[i:i + max_series]
        for y0, y1 in _chunks(first_year, last_year, width):
            body = {"seriesid": batch, "startyear": str(y0), "endyear": str(y1)}
            if key:
                body["registrationkey"] = key
            tag = hashlib.sha1(json.dumps(body | {"registrationkey": None}, sort_keys=True).encode()).hexdigest()[:12]
            f = client.fetch(url, "bls", f"bls_{y0}_{y1}_{tag}.json", method="POST", json=body)
            parsed = parse_response(json.loads(f.path.read_text(encoding="utf-8")))
            for sid, obs in parsed.items():
                for o in obs:
                    rows.append({"series_id": sid, **o})
            prov.append({"url": f.url, "file": f.path.name, "sha256": f.sha256,
                         "retrieved_utc": f.retrieved_utc, "years": [y0, y1], "series": batch})
    df = pd.DataFrame(rows, columns=["series_id", "period", "value", "footnotes"])
    if not df.empty:
        df["period"] = pd.PeriodIndex(df["period"], freq="M")
        df = df.drop_duplicates(["series_id", "period"]).sort_values(["series_id", "period"])
    return df, prov
