"""Download named BLS series without rerunning the whole audit.

Used when a series is added to the registry after the audit (e.g. CUUR0000SA0 for the
headline-CPI check). Existing raw files are not touched, so the data behind earlier
results do not change. Usage, from pipelines/:

    python -m fizz.fetch_one CUUR0000SA0
"""
from __future__ import annotations

import sys

import yaml

from .net import PoliteClient, ROOT
from .sources import bls


def main(ids: list[str]) -> None:
    reg = yaml.safe_load((ROOT / "data" / "metadata" / "registry.yaml").read_text(encoding="utf-8"))
    known = {e["id"] for e in reg["price_series"] if e["source"] == "bls"}
    unknown = [i for i in ids if i not in known]
    if unknown:
        raise SystemExit(f"Not in the registry as BLS series: {unknown}. Register them first.")
    df, prov = bls.fetch_series(PoliteClient(), ids, first_year=1913)
    for i in ids:
        d = df[df.series_id == i]
        if d.empty:
            print(f"{i}: no data returned")
        else:
            print(f"{i}: {d.value.notna().sum()} months, {d.period.min()} to {d.period.max()}, "
                  f"{d.value.isna().sum()} marked unavailable")
    print(f"{len(prov)} file(s) written to data/raw/bls")


if __name__ == "__main__":
    main(sys.argv[1:] or ["CUUR0000SA0"])
