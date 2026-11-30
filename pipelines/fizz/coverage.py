"""Coverage and gap statistics for monthly series. Pure functions, no I/O."""
from __future__ import annotations

import pandas as pd


def monthly_coverage(s: pd.Series) -> dict:
    """Summarise a monthly series indexed by pandas Period('M') or month-start dates.

    Missing values may appear either as NaN rows or as months absent from the
    index; both count as gaps. Nothing is filled or interpolated.
    """
    if s.empty:
        return {"n_obs": 0, "first": None, "last": None, "span_months": 0,
                "n_missing": 0, "missing_months": [], "longest_gap": 0}
    idx = s.index if isinstance(s.index, pd.PeriodIndex) else pd.PeriodIndex(s.index, freq="M")
    s = pd.Series(s.to_numpy(), index=idx).sort_index()
    if s.index.has_duplicates:
        raise ValueError(f"duplicate months: {s.index[s.index.duplicated()].astype(str).tolist()[:5]}")
    valid = s.dropna()
    if valid.empty:
        return {"n_obs": 0, "first": None, "last": None, "span_months": 0,
                "n_missing": len(s), "missing_months": [str(p) for p in s.index], "longest_gap": len(s)}
    full = pd.period_range(valid.index.min(), valid.index.max(), freq="M")
    present = set(valid.index)
    missing = [p for p in full if p not in present]
    longest = run = 0
    for p in full:
        run = run + 1 if p not in present else 0
        longest = max(longest, run)
    return {
        "n_obs": int(len(valid)),
        "first": str(valid.index.min()),
        "last": str(valid.index.max()),
        "span_months": int(len(full)),
        "n_missing": len(missing),
        "missing_months": [str(p) for p in missing],
        "longest_gap": int(longest),
    }
