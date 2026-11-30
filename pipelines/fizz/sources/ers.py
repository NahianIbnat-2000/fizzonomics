"""USDA ERS Sugar and Sweeteners Yearbook price file (long format, public domain).

One row per value, with columns including Table_number, Commodity_desc2,
Attribute_desc, Unit, Year, Year_cat, Period (month number), Period_cat, Value.
"""
from __future__ import annotations

import pandas as pd


def monthly_series(df: pd.DataFrame, table: str, commodity_contains: str) -> dict[str, pd.Series]:
    """Monthly calendar-year series from one table, one per (Attribute_desc, Unit).

    Returns {"<commodity> | <attribute> | <unit>": Series indexed by monthly Period}.
    Blank values stay as NaN so they count as gaps. Raises if a month repeats
    within one series, so silent double counting is impossible.
    """
    sel = df[(df["Table_number"].astype(str).str.strip() == str(table))
             & (df["Commodity_desc2"].astype(str).str.contains(commodity_contains, case=False, regex=False))
             & (df["Period_cat"] == "Month")
             & (df["Year_cat"].fillna("Calendar") == "Calendar")]
    out = {}
    for (comm, attr, unit), g in sel.groupby(["Commodity_desc2", "Attribute_desc", "Unit"], dropna=False):
        per = pd.PeriodIndex([f"{int(float(y))}-{int(float(m)):02d}" for y, m in zip(g["Year"], g["Period"])], freq="M")
        vals = pd.to_numeric(g["Value"], errors="coerce").to_numpy()
        s = pd.Series(vals, index=per).sort_index()
        if s.index.has_duplicates:
            raise ValueError(f"ERS table {table} '{comm}' / '{attr}': repeated months")
        out[f"{comm} | {attr} | {unit}"] = s
    return out
