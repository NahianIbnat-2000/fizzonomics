"""World Bank Pink Sheet monthly workbook (CC BY 4.0).

The workbook layout has shifted over the years, so the parser looks for the
header row by content instead of assuming a fixed row number.
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

MONTH = re.compile(r"^(\d{4})M(\d{2})$")
MISSING = {"..", "…", "", "n.a.", "na"}


def _norm(x) -> str:
    return re.sub(r"\s+", " ", str(x)).strip().lower()


def parse_monthly(path: Path, wanted: dict[str, str], sheet: str = "Monthly Prices") -> tuple[pd.DataFrame, dict]:
    """Return (wide frame indexed by monthly Period, column report).

    `wanted` maps our short name -> workbook column label (case-insensitive).
    The report lists each wanted column, the label matched, and its units row.
    Columns that cannot be found are reported, never silently dropped.
    """
    raw = pd.read_excel(path, sheet_name=sheet, header=None, dtype=object)
    header_row = None
    for i in range(min(len(raw), 30)):
        cells = {_norm(v) for v in raw.iloc[i].tolist()}
        if any("crude oil" in c for c in cells):
            header_row = i
            break
    if header_row is None:
        raise ValueError("Pink Sheet: header row with 'Crude oil' not found in first 30 rows")
    labels = [_norm(v) for v in raw.iloc[header_row].tolist()]
    units = raw.iloc[header_row + 1].tolist() if header_row + 1 < len(raw) else [None] * len(labels)

    date_col = raw.columns[0]
    body = raw.iloc[header_row + 1:]
    mask = body[date_col].astype(str).str.strip().str.match(MONTH)
    body = body[mask]
    periods = pd.PeriodIndex([f"{m.group(1)}-{m.group(2)}" for m in
                              (MONTH.match(str(v).strip()) for v in body[date_col])], freq="M")

    out, report = {}, {}
    for short, label in wanted.items():
        target = _norm(label)
        hits = [j for j, l in enumerate(labels) if l == target]
        if not hits:
            hits = [j for j, l in enumerate(labels) if l.startswith(target)]
        if len(hits) != 1:
            report[short] = {"label": label, "found": False, "matches": len(hits)}
            continue
        j = hits[0]
        vals = []
        for v in body.iloc[:, j].tolist():
            sv = _norm(v)
            vals.append(None if sv in MISSING or v is None else float(v))
        out[short] = vals
        report[short] = {"label": raw.iloc[header_row, j], "found": True, "units": units[j]}
    df = pd.DataFrame(out, index=periods)
    return df, report
