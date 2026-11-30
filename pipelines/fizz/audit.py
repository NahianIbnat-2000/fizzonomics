"""Phase 1 data feasibility audit.

    export FIZZ_CONTACT_EMAIL=you@example.org   # required (SEC/BLS fair access)
    export BLS_API_KEY=...                      # optional, free; allows 20-year requests
    python -m fizz.audit                        # run from pipelines/

Downloads every registered dataset into data/raw/ (Bronze), then writes
data/metadata/audit/: AUDIT_REPORT.md, price_series.csv, gaps.csv,
companies.csv, provenance.json. A failed source is recorded as failed; the
audit never substitutes estimates for data it could not get.
"""
from __future__ import annotations

import json
import traceback
from datetime import datetime, timezone

import pandas as pd
import yaml

from .coverage import monthly_coverage
from .net import ROOT, PoliteClient
from .sources import bls, ers, pinksheet, sec

META = ROOT / "data" / "metadata"
OUT = META / "audit"


def _err(e: Exception) -> str:
    return f"{type(e).__name__}: {e}".splitlines()[0][:300]


def audit_bls(client, reg) -> tuple[list[dict], list[dict], list[dict]]:
    entries = [e for e in reg["price_series"] if e["source"] == "bls"]
    ids = [e["id"] for e in entries]
    rows, gaps, prov = [], [], []
    try:
        df, prov = bls.fetch_series(client, ids, first_year=1913)
    except Exception as e:  # noqa: BLE001
        return [{"id": i, "status": "download_failed", "error": _err(e)} for i in ids], [], []
    for e in entries:
        s = df[df.series_id == e["id"]].set_index("period")["value"] if not df.empty else pd.Series(dtype=float)
        if s.empty:
            rows.append({"id": e["id"], "role": e["role"], "status": "no_data_returned"})
            continue
        cov = monthly_coverage(s)
        notes = df[(df.series_id == e["id"]) & (df.footnotes != "")]["footnotes"].unique().tolist()
        rows.append({"id": e["id"], "role": e["role"], "status": "downloaded",
                     "n_obs": cov["n_obs"], "first": cov["first"], "last": cov["last"],
                     "n_missing": cov["n_missing"], "longest_gap": cov["longest_gap"],
                     "listed_range": e.get("listed_range"), "footnotes": "; ".join(notes)[:300]})
        gaps += [{"dataset": e["id"], "missing_month": m} for m in cov["missing_months"]]
    return rows, gaps, prov


def audit_pinksheet(client, reg) -> tuple[list[dict], list[dict], list[dict]]:
    c = reg["commodities"]
    try:
        f = client.fetch(c["url"], "pinksheet", "CMO-Historical-Data-Monthly.xlsx")
        wide, report = pinksheet.parse_monthly(f.path, c["columns"])
    except Exception as e:  # noqa: BLE001
        return [{"id": f"pinksheet:{k}", "status": "download_or_parse_failed", "error": _err(e)}
                for k in c["columns"]], [], []
    rows, gaps = [], []
    for short, rep in report.items():
        if not rep["found"]:
            rows.append({"id": f"pinksheet:{short}", "status": "column_not_found",
                         "error": f"label '{rep['label']}' matched {rep['matches']} columns"})
            continue
        cov = monthly_coverage(wide[short])
        rows.append({"id": f"pinksheet:{short}", "role": "commodity", "status": "downloaded",
                     "label": str(rep["label"]), "units": str(rep["units"]),
                     "n_obs": cov["n_obs"], "first": cov["first"], "last": cov["last"],
                     "n_missing": cov["n_missing"], "longest_gap": cov["longest_gap"]})
        gaps += [{"dataset": f"pinksheet:{short}", "missing_month": m} for m in cov["missing_months"]]
    prov = [{"url": f.url, "file": f.path.name, "sha256": f.sha256, "retrieved_utc": f.retrieved_utc}]
    return rows, gaps, prov


def audit_sec(client, reg) -> tuple[list[dict], list[dict]]:
    c = reg["companies"]
    rule = c["eligibility_rule"]
    tickers = [u["ticker"] for u in c["universe"]]
    rows, prov = [], []
    try:
        ciks = sec.resolve_ciks(client, c["tickers_url"], tickers)
    except Exception as e:  # noqa: BLE001
        return [{"ticker": t, "status": "ticker_file_failed", "error": _err(e)} for t in tickers], []
    for u in c["universe"]:
        t, cik = u["ticker"], ciks.get(u["ticker"])
        row = {"ticker": t, "class": u["class"], "cik": cik,
               "cik_matches_expected": cik == u["expected_cik"]}
        if cik is None:
            rows.append(row | {"status": "ticker_not_in_sec_file"})
            continue
        try:
            f = client.fetch(c["companyfacts_url"].format(cik=cik), "sec", f"companyfacts_{cik:010d}.json")
            facts = json.loads(f.path.read_text(encoding="utf-8"))
            cov = sec.firm_coverage(facts, ifrs="20-F" in u.get("filer", ""))
            eligible = cov["quarters_usable"] >= rule["min_quarters"]
            if not eligible:
                # Diagnostic only: which revenue/cost-like tags does this firm use, in any namespace?
                found = []
                for ns, tags in facts.get("facts", {}).items():
                    for tag, body in tags.items():
                        if any(w in tag.lower() for w in ("revenue", "sales", "costof")):
                            n = sum(1 for obs in body.get("units", {}).values() for o in obs if "start" in o)
                            found.append(f"{ns}:{tag} ({n})")
                cov["candidate_tags"] = "; ".join(sorted(found)[:25])
            rows.append(row | cov | {"status": "downloaded", "eligible_core_panel": eligible,
                                     "rule": f">= {rule['min_quarters']} usable quarters"})
            prov.append({"ticker": t, "url": f.url, "sha256": f.sha256, "retrieved_utc": f.retrieved_utc})
        except Exception as e:  # noqa: BLE001
            rows.append(row | {"status": "companyfacts_failed", "error": _err(e)})
    return rows, prov


def audit_inspect(client, reg) -> list[dict]:
    """Download each file in `inspect_files` and describe it, without interpreting it."""
    out = []
    for item in reg.get("inspect_files", []):
        row = {"id": item["id"], "url": item["url"]}
        try:
            name = item["id"] + (".csv" if ".csv" in item["url"] else ".xlsx")
            f = client.fetch(item["url"], "inspect", name)
            if name.endswith(".csv"):
                df = pd.read_csv(f.path, dtype=str, encoding_errors="replace")
            else:
                df = pd.read_excel(f.path, dtype=str)
            cols = [str(c) for c in df.columns]
            cells = [str(v) for v in df.head(200).to_numpy().ravel() if v is not None and v == v]
            text = " ".join(cols + cells).lower()
            row |= {"status": "downloaded", "rows": len(df), "columns": cols[:40],
                    "mentions_hfcs": ("hfcs" in text) or ("high fructose" in text) or ("high-fructose" in text),
                    "sha256": f.sha256, "retrieved_utc": f.retrieved_utc}
            # Count any registered series inside this file, exactly like the price series
            series_rows, gap_rows = [], []
            for spec in item.get("series", []):
                try:
                    found = ers.monthly_series(df, spec["table"], spec["commodity"])
                except Exception as e:  # noqa: BLE001
                    series_rows.append({"id": spec["id"], "status": "parse_failed", "error": _err(e)})
                    continue
                if not found:
                    series_rows.append({"id": spec["id"], "status": "not_found_in_file"})
                for label, s in found.items():
                    cov = monthly_coverage(s)
                    sid = spec["id"] if len(found) == 1 else f"{spec['id']} [{label.split(' | ')[1]}]"
                    series_rows.append({"id": sid, "role": spec["role"], "status": "downloaded",
                                        "label": label, "units": label.split(" | ")[-1],
                                        "n_obs": cov["n_obs"], "first": cov["first"], "last": cov["last"],
                                        "n_missing": cov["n_missing"], "longest_gap": cov["longest_gap"]})
                    gap_rows += [{"dataset": sid, "missing_month": m} for m in cov["missing_months"]]
            row["_series"], row["_gaps"] = series_rows, gap_rows
            # Write a readable sample so the content can be checked by eye
            df.head(60).to_csv(OUT / f"{item['id']}_sample.csv", index=False)
            # Distinct values of each text column with few levels (e.g. series names)
            levels = {str(c): sorted(str(v) for v in df[c].dropna().unique())[:60]
                      for c in df.columns if df[c].nunique() <= 60}
            (OUT / f"{item['id']}_levels.json").write_text(json.dumps(levels, indent=1, default=str), encoding="utf-8")
        except Exception as e:  # noqa: BLE001
            row |= {"status": "download_or_read_failed", "error": _err(e)}
        out.append(row)
    return out


def write_report(stamp, price_rows, gaps, firm_rows, reg, inspect_rows=()) -> str:
    def table(rows, cols):
        if not rows:
            return "_none_\n"
        lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
        for r in rows:
            lines.append("| " + " | ".join("" if r.get(c) is None else str(r.get(c)) for c in cols) + " |")
        return "\n".join(lines) + "\n"

    blocked = [o for o in reg.get("other", []) if o.get("status") == "blocked"]
    ok = sum(r.get("status") == "downloaded" for r in price_rows)
    md = [f"# Fizzonomics Phase 1 data audit\n\nGenerated {stamp} by `python -m fizz.audit`. "
          "Every number below was computed from files downloaded in this run; nothing is estimated.\n",
          f"Price series downloaded: {ok} of {len(price_rows)}.\n",
          "## Price and commodity series\n",
          table(price_rows, ["id", "status", "n_obs", "first", "last", "n_missing", "longest_gap", "units", "error"]),
          f"\nMissing months listed individually in `gaps.csv` ({len(gaps)} rows).\n",
          "## Companies (SEC XBRL)\n",
          table(firm_rows, ["ticker", "cik", "cik_matches_expected", "status", "quarters_usable",
                            "quarters_direct", "first_quarter_end", "last_quarter_end",
                            "eligible_core_panel", "revenue_tag", "cost_tag", "currencies", "error"]),
          "\n### Tags found for firms that fail the rule (diagnostic)\n",
          table([r for r in firm_rows if r.get("candidate_tags")], ["ticker", "candidate_tags"]),
          "\n## Files inspected (content not yet interpreted)\n",
          table(list(inspect_rows), ["id", "status", "rows", "mentions_hfcs", "columns", "error"]),
          "\n## Blocked datasets\n",
          table(blocked, ["id", "title", "note"])]
    return "\n".join(md)


def main() -> None:
    reg = yaml.safe_load((META / "registry.yaml").read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    client = PoliteClient()
    log = []

    def step(name, fn):
        try:
            return fn()
        except Exception:  # noqa: BLE001
            log.append({"step": name, "traceback": traceback.format_exc()})
            return None

    b = step("bls", lambda: audit_bls(client, reg)) or ([], [], [])
    p = step("pinksheet", lambda: audit_pinksheet(client, reg)) or ([], [], [])
    s = step("sec", lambda: audit_sec(client, reg)) or ([], [])
    ins = step("inspect", lambda: audit_inspect(client, reg)) or []

    price_rows, gaps = b[0] + p[0], b[1] + p[1]
    for r in ins:  # series counted inside inspected files join the price table
        price_rows += r.pop("_series", [])
        gaps += r.pop("_gaps", [])
    pd.DataFrame(price_rows).to_csv(OUT / "price_series.csv", index=False)
    pd.DataFrame(gaps, columns=["dataset", "missing_month"]).to_csv(OUT / "gaps.csv", index=False)
    pd.DataFrame(s[0]).to_csv(OUT / "companies.csv", index=False)
    (OUT / "provenance.json").write_text(json.dumps(
        {"run_utc": stamp, "bls": b[2], "pinksheet": p[2], "sec": s[1], "errors": log}, indent=2), encoding="utf-8")
    (OUT / "AUDIT_REPORT.md").write_text(write_report(stamp, price_rows, gaps, s[0], reg, ins), encoding="utf-8")
    print((OUT / "AUDIT_REPORT.md").read_text(encoding="utf-8"))
    if log:
        print(f"\n{len(log)} step(s) raised errors; see provenance.json")


if __name__ == "__main__":
    main()
