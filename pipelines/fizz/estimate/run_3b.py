"""Phase 3b: instability checks (plan section 7, items v and vi) and the headline-CPI control.

Usage, from pipelines/:   python -m fizz.estimate.run_3b
Writes research/outputs/phase3b/. Phase 3 outputs are not touched.
Implementation choices are fixed in docs/deviations.md (row "Phase 3b implementation choices").
"""
from __future__ import annotations

import json
from dataclasses import replace
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from . import instability as ins, lp, mtest
from .run import GOLD, OUT, PRIMARY, S1_DRIVERS, S1_START, S2_START, H_TEST

OUT3B = OUT / "phase3b"
BOOT = 499   # deviations: bootstrap p-values for the break tests


def main() -> None:
    OUT3B.mkdir(parents=True, exist_ok=True)
    df = pd.read_parquet(GOLD)
    s1 = replace(PRIMARY["S1"], start=S1_START)
    s2 = replace(PRIMARY["S2"], start=S2_START)

    # ---------------- (v) sup-Wald break tests at h = 12
    plan = [(s1, [c]) for c in S1_DRIVERS] + [(s1, S1_DRIVERS), (s2, ["y_ppi"])]
    rows, paths = [], []
    for spec, drv in plan:
        label = f"{spec.name}:{'+'.join(drv)}"
        r = ins.sup_wald(df, spec, drv, h=H_TEST, boot=BOOT)
        rn = ins.sup_wald(df, spec, drv, h=H_TEST, nw=True, boot=BOOT)
        crit = float(np.quantile(ins.sup_wald_null(r["restrictions"]), 0.95))
        rows.append({"test": label, "n": r["n"], "k": r["k"], "restrictions": r["restrictions"],
                     "sup_wald_hc1": r["sup_wald"], "crit_5pct_asy": crit, "p_hc1_asy": r["p_asymptotic"],
                     "crit_5pct_boot": r["crit_boot_5pct"], "p_hc1_boot": r["p_boot"],
                     "break_date_hc1": r["break_date"],
                     "sup_wald_nw": rn["sup_wald"], "p_nw_asy": rn["p_asymptotic"], "p_nw_boot": rn["p_boot"],
                     "crit_5pct_boot_nw": rn["crit_boot_5pct"], "break_date_nw": rn["break_date"],
                     "candidates": " to ".join(r["candidate_range"]),
                     "min_nonzero_side": min(min(v.values()) for v in r["support_at_break"].values()),
                     "support_at_break": json.dumps(r["support_at_break"])})
        paths.append(r["path"].rename("wald_hc1").to_frame().assign(test=label).reset_index())
    bt = pd.DataFrame(rows)
    bt["p_hc1_boot_holm"] = mtest.holm(bt.p_hc1_boot.to_numpy())
    bt.to_csv(OUT3B / "break_tests.csv", index=False)
    pd.concat(paths).to_csv(OUT3B / "break_wald_paths.csv", index=False)

    # ---------------- (vi) rolling 15-year windows, descriptive
    roll = pd.concat([ins.rolling(df, s1, h=H_TEST),
                      ins.rolling(df, s2, h=H_TEST),
                      ins.rolling(df, replace(s1, name="S1_only_oil_extra", drivers=["c_oil"]), h=H_TEST)])
    roll.to_csv(OUT3B / "rolling_h12.csv", index=False)

    # ---------------- headline CPI instead of core CPI
    head = []
    have_headline = "z_headline_cpi" in df and df["z_headline_cpi"].notna().sum() > 200
    if have_headline:
        for spec in (replace(s1, name="S1_headline_cpi", controls=["z_headline_cpi"]),
                     replace(s2, name="S2_headline_cpi", controls=["z_headline_cpi"])):
            t = lp.estimate(df, spec, sims=2_000)["table"]
            head.append(t)
        pd.concat(head).to_csv(OUT3B / "headline_cpi_irf.csv", index=False)

    meta = {"run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "gold_file": str(GOLD.name), "gold_last_month": str(df.period.max().date()),
            "headline_cpi_available": bool(have_headline),
            "null_sims": 20_000, "null_grid": 5_000, "trim": 0.15, "break_boot_draws": BOOT, "break_boot_block": 24}
    (OUT3B / "run_meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    write_md(bt, roll, pd.concat(head) if head else None, meta)
    print((OUT3B / "RESULTS_3B.md").read_text(encoding="utf-8"))


def _f(x, d=3):
    return "" if pd.isna(x) else f"{x:.{d}f}"


def write_md(bt, roll, head, meta) -> None:
    L = ["# Phase 3b results (generated, do not edit)\n",
         f"Run {meta['run_utc']}. Exploratory checks from analysis plan section 7 (v, vi) and the headline-CPI control.\n",
         "## sup-Wald break tests, h = 12, 15% trimming\n",
         "Bootstrap p-values are the basis for conclusions (see deviations); asymptotic ones are shown for comparison.\n",
         "| Test | n | Restr. | sup-Wald (HC1) | 5% crit asy / boot | p asy | p boot | p boot Holm | Break date | sup-Wald (NW) | p NW boot | Fewest sign changes on one side |",
         "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in bt.itertuples():
        L.append(f"| {r.test} | {r.n} | {r.restrictions} | {_f(r.sup_wald_hc1, 2)} | {_f(r.crit_5pct_asy, 1)} / {_f(r.crit_5pct_boot, 1)} | "
                 f"{_f(r.p_hc1_asy)} | {_f(r.p_hc1_boot)} | {_f(r.p_hc1_boot_holm)} | {r.break_date_hc1} | {_f(r.sup_wald_nw, 2)} | "
                 f"{_f(r.p_nw_boot)} | {r.min_nonzero_side} |")
    L += ["\n## Rolling 15-year windows, h = 12 (descriptive)\n",
          "| Spec | Driver | Windows | k | b+ min | b+ max | theta min | theta max | Last window b+ (se) | Last window theta (se) |",
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for (s, c), g in roll.groupby(["spec", "driver"], sort=False):
        last = g.iloc[-1]
        L.append(f"| {s} | {c} | {len(g)} | {int(g.k.iloc[0])} | {_f(g.b_pos.min())} | {_f(g.b_pos.max())} | "
                 f"{_f(g.theta.min())} | {_f(g.theta.max())} | {_f(last.b_pos)} ({_f(last.se_pos)}) | "
                 f"{_f(last.theta)} ({_f(last.se_theta)}) |")
    L.append("\n## Headline CPI as the inflation control, h = 12\n")
    if head is None:
        L.append("Not run: z_headline_cpi is missing. Run `python -m fizz.fetch_one CUUR0000SA0`, then `python -m fizz.build`.")
    else:
        L += ["| Spec | Driver | n | b+ (se) | b- (se) | theta (se) |", "| --- | --- | --- | --- | --- | --- |"]
        for r in head[head.h == H_TEST].itertuples():
            L.append(f"| {r.spec} | {r.driver} | {r.n} | {_f(r.b_pos)} ({_f(r.se_pos)}) | {_f(r.b_neg)} ({_f(r.se_neg)}) | "
                     f"{_f(r.theta)} ({_f(r.se_theta)}) |")
    (OUT3B / "RESULTS_3B.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
