"""Copy estimation results into small JSON files for the website.

Reads only files written by the estimation scripts in research/outputs/. Nothing is
recomputed or rounded for display here except to 4 decimals; the website shows what
the pipeline produced. Usage, from pipelines/:   python -m fizz.export_site
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

import pandas as pd

import yaml

from . import affordability, evidence, ingredients
from .net import ROOT

OUT = ROOT / "research" / "outputs"
SITE = ROOT / "website" / "public" / "data"
RES = SITE / "results"

# Specifications the site charts, with plain labels. Others stay in the CSVs on GitHub.
IRF_SPECS = {
    "S1_primary": "Full sample, 1995 to 2025 (pre-registered)",
    "C1_S1_pre_break": "Before the 2020 break only",
    "C2_S1_relative_to_food": "Relative to grocery prices",
    "S2_primary": "Full sample, 1979 to 2025 (pre-registered)",
}
DRIVER_LABEL = {"c_hfcs42": "Corn syrup (HFCS-42)", "c_aluminium": "Aluminium", "c_oil": "Crude oil",
                "y_ppi": "Producer prices"}
TEST_LABEL = {
    "P1_c_hfcs42": "Corn syrup rises pass to producer prices",
    "P2_c_aluminium": "Aluminium rises pass to producer prices",
    "P3_c_oil": "Oil rises pass to producer prices",
    "A1_c_hfcs42": "Corn syrup: rises and falls pass through differently",
    "A2_c_aluminium": "Aluminium: rises and falls pass through differently",
    "A3_c_oil": "Oil: rises and falls pass through differently",
    "S1_ppi_to_cpi": "Producer price rises pass to shelf prices",
    "S2_ppi_to_cpi_asym": "Producer to shelf: rises and falls pass through differently",
}


def _r(x, d=4):
    return None if pd.isna(x) else round(float(x), d)


def count_specifications() -> int:
    """Distinct specifications estimated: local-projection specs in every IRF file, plus the two NARDL models."""
    names: set[str] = set()
    for f in (OUT / "lp_irf.csv", OUT / "phase3b" / "headline_cpi_irf.csv", OUT / "oil_check" / "irf.csv"):
        if f.exists():
            names |= set(pd.read_csv(f, usecols=["spec"]).spec)
    for f in (OUT / "firm" / "primary.csv", OUT / "firm" / "robustness.csv"):
        if f.exists():
            names |= set(pd.read_csv(f, usecols=["spec"]).spec)
    if (OUT / "firm" / "class_proxy.csv").exists():
        names.add("F_class_proxy")
    nardl = OUT / "nardl.json"
    return len(names) + (len(json.loads(nardl.read_text(encoding="utf-8"))) if nardl.exists() else 0)


def irf_json() -> dict:
    frames = [pd.read_csv(f) for f in (OUT / "lp_irf.csv", OUT / "oil_check" / "irf.csv") if f.exists()]
    d = pd.concat(frames)
    out = {}
    for spec, label in IRF_SPECS.items():
        g = d[d.spec == spec]
        if g.empty:
            continue
        drivers = {}
        for c, gc in g.groupby("driver", sort=False):
            gc = gc.sort_values("h")
            drivers[c] = {"label": DRIVER_LABEL.get(c, c), "n_h12": int(gc[gc.h == 12].n.iloc[0]) if (gc.h == 12).any() else None,
                          "points": [{"h": int(r.h), "b_pos": _r(r.b_pos), "se_pos": _r(r.se_pos),
                                      "b_neg": _r(r.b_neg), "se_neg": _r(r.se_neg),
                                      "theta": _r(r.theta), "se_theta": _r(r.se_theta)} for r in gc.itertuples()]}
        out[spec] = {"label": label, "start": str(g.start_used.min()), "end": str(g.end_used.max()), "drivers": drivers}
    return out


def tests_json() -> list[dict]:
    p = pd.read_csv(OUT / "primary_tests.csv")
    return [{"id": r.test, "label": TEST_LABEL.get(r.test, r.test), "estimate": _r(r.estimate), "se": _r(r.se_hc1),
             "p_raw": _r(r.p_raw, 3), "p_boot": _r(r.p_boot_single, 3), "p_holm": _r(r.p_holm, 3),
             "p_rw": _r(r.p_romano_wolf, 3), "n": int(r.n)} for r in p.itertuples()]


def rolling_json() -> dict:
    f = OUT / "phase3b" / "rolling_h12.csv"
    if not f.exists():
        return {}
    d = pd.read_csv(f)
    keep = {("S1_only_oil_extra", "c_oil"): "Oil to producer prices (oil as the only input)",
            ("S2_primary", "y_ppi"): "Producer to shelf prices"}
    out = {}
    for (s, c), label in keep.items():
        g = d[(d.spec == s) & (d.driver == c)]
        out[f"{s}:{c}"] = {"label": label, "k": int(g.k.iloc[0]),
                           "points": [{"end": r.window_end[:7], "start": r.window_start[:7], "b": _r(r.b_pos),
                                       "se": _r(r.se_pos)} for r in g.itertuples()]}
    return out


def breaks_json() -> list[dict]:
    f = OUT / "phase3b" / "break_tests.csv"
    if not f.exists():
        return []
    d = pd.read_csv(f)
    return [{"test": r.test, "break_date": r.break_date_hc1[:7], "p_boot": _r(r.p_hc1_boot, 3),
             "p_boot_holm": _r(r.p_hc1_boot_holm, 3), "p_nw_boot": _r(r.p_nw_boot, 3),
             "min_changes": int(r.min_nonzero_side)} for r in d.itertuples()]


def oil_check_json() -> dict:
    f = OUT / "oil_check" / "tests_h12.csv"
    if not f.exists():
        return {}
    d = pd.read_csv(f)
    meta = json.loads((OUT / "oil_check" / "run_meta.json").read_text(encoding="utf-8"))
    return {"verdict": meta["verdict"],
            "rows": [{"spec": r.spec, "test": r.test, "estimate": _r(r.estimate), "se": _r(r.se_hc1),
                      "p_boot": _r(r.p_boot_single, 3), "n": int(r.n)} for r in d.itertuples()]}


FIRM_LABEL = {"c_hfcs42": "Corn syrup", "c_aluminium": "Aluminium", "c_oil": "Crude oil"}


def firm_json() -> dict:
    d = OUT / "firm"
    if not (d / "primary.csv").exists():
        return {}
    p = pd.read_csv(d / "primary.csv")
    rob = pd.read_csv(d / "robustness.csv")
    loo = rob[rob.spec.str.startswith("F_drop_")]
    mc = pd.read_csv(d / "margins_2019_vs_2022_25.csv")
    ex = pd.read_csv(d / "exposure.csv")
    return {
        "primary": [{"driver": r.driver, "label": FIRM_LABEL.get(r.driver, r.driver), "Lambda": _r(r.Lambda),
                     "se_cr1": _r(r.se_cr1), "se_dk": _r(r.se_dk), "p_wcr": _r(r.p_wcr, 3), "p_perm": _r(r.p_perm, 3),
                     "n": int(r.n), "units": int(r.units),
                     "loo_min": _r(loo[loo.driver == r.driver].Lambda.min()), "loo_max": _r(loo[loo.driver == r.driver].Lambda.max())}
                    for r in p.itertuples()],
        "margin_change": [{"unit": r["unit_id"], "class": r["class"], "gm_2019": _r(r["mean_2019"], 2),
                           "gm_2022_25": _r(r["mean_2022_25"], 2), "change_pp": _r(r["change_pp"], 2)}
                          for r in mc.to_dict("records")],
        "exposure": [{"unit": r["unit_id"], "cost_share": _r(r["cost_share_pct"], 2), "class": r["class_"]}
                     for r in ex.to_dict("records")],
        "meta": json.loads((d / "run_meta.json").read_text(encoding="utf-8")),
    }


def audit_json() -> dict:
    d = OUT / "audit"
    if not d.exists():
        return {}
    meta = json.loads((d / "run_meta.json").read_text(encoding="utf-8"))
    diag = json.loads((OUT / "diagnostics.json").read_text(encoding="utf-8"))
    return {"labels": meta["labels"],
            "coverage": pd.read_csv(d / "coverage_simulation.csv").round(4).to_dict("records"),
            "parsimonious": pd.read_csv(d / "parsimonious_h12.csv").round(4).to_dict("records"),
            "joint_cov": diag.get("joint_cov_audit", [])}


def deviations_json() -> list[dict]:
    """Rows of docs/deviations.md with a label derived from the 'Outcome data seen?' column (text kept verbatim)."""
    import re
    rows = []
    for line in (ROOT / "docs" / "deviations.md").read_text(encoding="utf-8").splitlines():
        if not re.match(r"^\| 20\d\d-\d\d-\d\d \|", line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4:
            continue
        date, change, reason, seen = cells[0], cells[1], cells[2], " | ".join(cells[3:])
        s = seen.lower()
        note = None
        if s.startswith("not applicable"):
            label = "Housekeeping"
        elif s.startswith("coverage counts") or s.startswith("no"):
            label = "Pre-estimation amendment"
        elif "not yet run" in s or "no firm-level estimate run" in s:
            label = "Pre-estimation amendment"
            note = "Made before the affected analysis was run, after other results had been seen."
        else:
            label = "Post-estimation amendment"
        kind = "Bug fix" if "bug" in (change + reason + seen).lower() else None
        rows.append({"date": date, "change": change, "reason": reason, "results_seen": seen, "label": label, "kind": kind, "note": note})
    return rows


def precision_json() -> dict:
    """Uncertainty Lab data: power, precision and measurement checks (research/outputs/precision/)."""
    d = OUT / "precision"
    if not (d / "precision_tests.csv").exists():
        return {}
    rd = lambda df: json.loads(df.round(5).to_json(orient="records"))
    curves = pd.read_csv(d / "power_curves.csv")
    return {"meta": json.loads((d / "run_meta.json").read_text(encoding="utf-8")),
            "tests": rd(pd.read_csv(d / "precision_tests.csv")),
            "power_curves": {t: rd(g.drop(columns="test")) for t, g in curves.groupby("test", sort=False)},
            "sample_length": rd(pd.read_csv(d / "sample_length.csv")),
            "change_frequency": rd(pd.read_csv(d / "change_frequency.csv")),
            "staleness": rd(pd.read_csv(d / "staleness_simulation.csv")),
            "economic_scale": rd(pd.read_csv(d / "economic_scale.csv"))}


def release_json() -> dict:
    from .versions import full_title, load
    v = load()
    return {"release": v["release"], "release_date": v["release_date"],
            "paper": {"version": v["paper"], "title": full_title(v["meta"]), "pdf": v["meta"]["paper"]["pdf_name"]}}


def build_files() -> dict:
    """Every results JSON file the website reads, as Python objects (meta.json carries a timestamp)."""
    runs = {}
    for name, f in [("phase3", OUT / "run_meta.json"), ("phase3b", OUT / "phase3b" / "run_meta.json"),
                    ("oil_check", OUT / "oil_check" / "run_meta.json")]:
        if f.exists():
            runs[name] = json.loads(f.read_text(encoding="utf-8")).get("run_utc")
    files = {"irf.json": irf_json(), "primary_tests.json": tests_json(), "rolling.json": rolling_json(),
             "breaks.json": breaks_json(), "oil_check.json": oil_check_json(),
             "firm.json": firm_json(),
             "evidence.json": evidence.build(),
             "deviations.json": deviations_json(),
             "preregistration.json": yaml.safe_load((ROOT / "docs" / "preregistration.yaml").read_text(encoding="utf-8")),
             "audit.json": audit_json(),
             "precision.json": precision_json(),
             "release.json": release_json(),
             "ingredients.json": ingredients.build(),
             "affordability.json": affordability.build(),
             "paper_labels.json": json.loads((ROOT / "research" / "paper" / "labels.json").read_text(encoding="utf-8")),
             "versions.json": yaml.safe_load((ROOT / "research" / "versions.yaml").read_text(encoding="utf-8")),
             "diagnostics.json": json.loads((OUT / "diagnostics.json").read_text(encoding="utf-8")) if (OUT / "diagnostics.json").exists() else {},
             "meta.json": {"exported_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "runs": runs}}
    files["meta.json"]["files"] = sorted(files)
    return files


def serialise(obj) -> str:
    # allow_nan=False: NaN is not valid JSON and would make the browser reject the whole file
    return json.dumps(obj, separators=(",", ":"), allow_nan=False)


def main() -> None:
    RES.mkdir(parents=True, exist_ok=True)
    files = build_files()
    for name, obj in files.items():
        (RES / name).write_text(serialise(obj), encoding="utf-8")
    stats_f = SITE / "site-stats.json"
    if stats_f.exists():
        s = json.loads(stats_f.read_text(encoding="utf-8"))
        s["models_estimated"] = count_specifications()
        stats_f.write_text(json.dumps(s, indent=1), encoding="utf-8")
    print("Wrote", ", ".join(files), "to website/public/data/results/;",
          f"specifications estimated: {count_specifications()}")


if __name__ == "__main__":
    main()
