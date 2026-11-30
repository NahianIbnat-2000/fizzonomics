"""Build Silver and Gold from Bronze, offline.

    cd pipelines
    python -m fizz.build

Needs the raw files the audit downloaded (data/raw/). Writes:
  data/silver/prices_monthly_long.parquet, firm_quarters.parquet
  data/gold/price_chain_monthly.parquet, firm_panel_quarterly.parquet, fizzonomics.duckdb
  data/gold/BUILD_REPORT.md, data_dictionary.json
  website/public/data/site-stats.json, datasets.json   (counts only, no results)
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

import duckdb
import pandas as pd
import yaml

from .export_site import count_specifications
from . import gold, schemas, silver
from .coverage import monthly_coverage
from .net import RAW, ROOT

META = ROOT / "data" / "metadata"
SILVER = ROOT / "data" / "silver"
GOLD = ROOT / "data" / "gold"
SITE = ROOT / "website" / "public" / "data"

LICENCE = {"BLS": "US government work, public domain; cite BLS",
           "World Bank Pink Sheet": "CC BY 4.0; cite World Bank Commodity Price Data (The Pink Sheet)",
           "USDA ERS": "US government work, public domain; cite USDA ERS"}


def _ciks() -> dict[str, int]:
    p = RAW / "sec" / "company_tickers.json"
    if not p.exists():
        return {}
    data = json.loads(p.read_text(encoding="utf-8"))
    return {v["ticker"].upper(): int(v["cik_str"]) for v in data.values()}


def dictionary() -> dict:
    d = {"period": "Month (first day). Monthly frequency, not seasonally adjusted.",
         "month": "Calendar month number, for month dummies.",
         "any_preliminary": "True if any BLS input that month is marked preliminary (revisable for up to 4 months).",
         "in_stage1_primary": "Stage 1 primary sample: 1994-01 onward (deviation of 2026-11-30).",
         "in_stage2_primary": "Stage 2 primary sample: first CPI carbonated drinks month (1978-01) onward.",
         "covid_window": "2020-03 to 2021-06, used to drop months in a robustness check.",
         "inflation_2021_23": "2021-01 to 2023-12, used for the instability interaction.",
         "c_hfcs55_spliced": "100 x ln HFCS-55 price: list price to 2016-12 rescaled by the mean 2017 spot/list ratio, spot price from 2017-01."}
    for name, sid in {**gold.OUTCOMES, **gold.DRIVERS}.items():
        d[name] = f"100 x ln of {sid}"
    for name in list(gold.OUTCOMES) + list(gold.DRIVERS) + ["c_hfcs55_spliced"]:
        d["d_" + name] = f"Monthly change in {name}: {name}(t) - {name}(t-1); missing if either month is missing."
        d["pos_" + name] = f"max(d_{name}, 0): rises only (>= 0)."
        d["neg_" + name] = f"min(d_{name}, 0): falls only (<= 0). Symmetry means equal coefficients on pos_ and neg_."
    return d


def write_parquet(df: pd.DataFrame, path: Path) -> bool:
    """Write only if the content changed. A Parquet file records the pandas and pyarrow versions that wrote it, so
    rewriting identical data after a library upgrade would change its hash, and with it the data snapshot of a
    published release. Returns True if the file was written."""
    if path.exists():
        try:
            old = pd.read_parquet(path)
            if list(old.columns) == list(df.columns) and old.dtypes.equals(df.dtypes) and old.equals(df.reset_index(drop=True)):
                return False
        except Exception:  # noqa: BLE001  unreadable old file: rewrite it
            pass
    df.to_parquet(path, index=False)
    return True


def main() -> None:
    reg = yaml.safe_load((META / "registry.yaml").read_text(encoding="utf-8"))
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for p in (SILVER, GOLD, SITE):
        p.mkdir(parents=True, exist_ok=True)

    # ---- Silver
    prices, notes = silver.prices_long(RAW, reg)
    if prices.empty:
        raise SystemExit("No raw price files found. Run `python -m fizz.audit` first.")
    schemas.prices_long.validate(prices)
    write_parquet(prices, SILVER / "prices_monthly_long.parquet")

    firms, fnotes = silver.firm_quarters(RAW, reg, _ciks())
    notes += fnotes
    if not firms.empty:
        schemas.firm_quarters.validate(firms)
    write_parquet(firms, SILVER / "firm_quarters.parquet")

    # ---- Gold
    chain, info = gold.price_chain(prices)
    if not write_parquet(chain, GOLD / "price_chain_monthly.parquet"):
        notes.append("Gold price chain unchanged; existing file kept (same data snapshot)")
    panel = gold.firm_panel(firms) if not firms.empty else firms
    if not panel.empty:
        schemas.firm_panel.validate(panel)
    write_parquet(panel, GOLD / "firm_panel_quarterly.parquet")
    (GOLD / "data_dictionary.json").write_text(json.dumps(dictionary(), indent=1), encoding="utf-8")

    con = duckdb.connect(str(GOLD / "fizzonomics.duckdb"))
    for name, path in [("prices_monthly_long", SILVER / "prices_monthly_long.parquet"),
                       ("firm_quarters", SILVER / "firm_quarters.parquet"),
                       ("price_chain_monthly", GOLD / "price_chain_monthly.parquet"),
                       ("firm_panel_quarterly", GOLD / "firm_panel_quarterly.parquet")]:
        con.execute(f"CREATE OR REPLACE VIEW {name} AS SELECT * FROM read_parquet('{path.as_posix()}')")
    con.close()

    # ---- Website catalogue: counts and coverage only, no estimates
    datasets = []
    for sid, g in prices.groupby("series_id"):
        cov = monthly_coverage(g.set_index(pd.PeriodIndex(g["period"], freq="M"))["value"])
        src = g["source"].iloc[0]
        datasets.append({"id": sid, "source": src, "units": g["units"].dropna().iloc[0] if g["units"].notna().any() else None,
                         "frequency": "monthly", "n_obs": cov["n_obs"], "first": cov["first"], "last": cov["last"],
                         "n_missing": cov["n_missing"], "licence": LICENCE[src], "download_allowed": True,
                         "retrieved_utc": g["retrieved_utc"].max()})
    latest = panel[panel["vintage"] == "latest"] if not panel.empty else panel
    stats = {
        "built_utc": stamp,
        "data_as_of": str(prices.dropna(subset=["value"])["period"].max().date()),
        "update_note": "Updated when the pipeline is re-run; not live data.",
        "price_series": int(prices["series_id"].nunique()),
        "price_observations": int(prices["value"].notna().sum()),
        "price_coverage": [datasets and min(d["first"] for d in datasets), datasets and max(d["last"] for d in datasets)],
        "companies_in_panel": int(latest["ticker"].nunique()) if not latest.empty else 0,
        "firm_quarters": int(latest["gross_margin"].notna().sum()) if not latest.empty else 0,
        "countries": 1,
        "models_estimated": count_specifications(),
    }
    (SITE / "datasets.json").write_text(json.dumps(datasets, indent=1), encoding="utf-8")
    (SITE / "site-stats.json").write_text(json.dumps(stats, indent=1), encoding="utf-8")

    # ---- Build report
    def tbl(df, cols):
        if df.empty:
            return "_none_\n"
        lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
        lines += ["| " + " | ".join(str(r[c]) for c in cols) + " |" for _, r in df[cols].iterrows()]
        return "\n".join(lines) + "\n"

    firm_sum = pd.DataFrame()
    if not latest.empty:
        firm_sum = (latest.groupby("unit_id")
                    .agg(quarters=("gross_margin", "count"), first=("period_end", "min"), last=("period_end", "max"),
                         derived_q4=("derived_q4", "sum"), off_calendar=("off_calendar", "sum"))
                    .reset_index())
    rows_per_stage = {
        "stage1_primary_months_all_inputs": int(chain.loc[chain["in_stage1_primary"],
                                                          ["d_y_ppi"] + [f"d_{c}" for c in gold.PRIMARY_STAGE1_DRIVERS]].dropna().shape[0]),
        "stage2_primary_months_all_inputs": int(chain.loc[chain["in_stage2_primary"], ["d_y_cpi", "d_y_ppi"]].dropna().shape[0]),
    }
    report = [f"# Fizzonomics build report\n\nBuilt {stamp} by `python -m fizz.build` from files in data/raw/. "
              "No model was estimated.\n",
              "## Notes\n", "\n".join(f"- {n}" for n in notes) or "_none_", "\n",
              "## Price chain (Gold)\n",
              f"- Months: {len(chain)} ({chain['period'].min().date()} to {chain['period'].max().date()})",
              f"- Stage 1 primary months with outcome change and all three primary driver changes: {rows_per_stage['stage1_primary_months_all_inputs']}",
              f"- Stage 2 primary months with CPI and PPI changes: {rows_per_stage['stage2_primary_months_all_inputs']}",
              f"- HFCS-55 splice ratio (mean 2017 spot/list): {info['hfcs55_splice_ratio']}",
              f"- Series expected but missing: {info['missing_series'] or 'none'}\n",
              "## Firm panel (Gold, latest-filed vintage)\n", tbl(firm_sum, list(firm_sum.columns)) if not firm_sum.empty else "_none_\n",
              "## Site statistics written\n", "```json\n" + json.dumps(stats, indent=1) + "\n```\n"]
    (GOLD / "BUILD_REPORT.md").write_text("\n".join(report), encoding="utf-8")
    print((GOLD / "BUILD_REPORT.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
