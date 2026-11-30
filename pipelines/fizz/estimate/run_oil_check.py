"""Oil check after the Phase 3b break (specifications and reading rule fixed in docs/deviations.md).

Usage, from pipelines/:   python -m fizz.estimate.run_oil_check
Needs z_food_cpi in the Gold table for C2 and C3:
    python -m fizz.fetch_one CUUR0000SAF11   then   python -m fizz.build
Writes research/outputs/oil_check/.
"""
from __future__ import annotations

import json
from dataclasses import replace
from datetime import datetime, timezone

import pandas as pd

from . import lp, mtest
from .run import GOLD, OUT, PRIMARY, S1_DRIVERS, S1_START, H_TEST

OUTC = OUT / "oil_check"


def specs(have_food: bool) -> list[lp.LPSpec]:
    s1 = replace(PRIMARY["S1"], start=S1_START)
    out = [replace(s1, name="C1_S1_pre_break", end="2020-09-01")]
    if have_food:
        out += [replace(s1, name="C2_S1_relative_to_food", deflate_by="z_food_cpi"),
                replace(s1, name="C3_S1_food_lags", controls=["z_core_cpi", "z_food_cpi"])]
    return out


def verdict(c1: pd.Series | None, c2: pd.Series | None) -> str:
    """Reading rule from docs/deviations.md. c1, c2: rows of the oil P test (estimate, t, p_boot_single)."""
    passes = lambda r: r.t >= 1.96 and r.p_boot_single < 0.05
    if c1 is not None and (c1.estimate < 0.05 or c1.p_boot_single >= 0.10):
        return "no evidence of oil pass-through outside the 2020s price surge"   # decided by C1 alone
    if c1 is None or c2 is None:
        return "not decided: C2 not run (food-at-home CPI missing)"
    if passes(c1) and passes(c2):
        return "pass-through: oil rises keep t >= 1.96 and bootstrap p < 0.05 in C1 and C2"
    return "inconclusive"


def main() -> None:
    OUTC.mkdir(parents=True, exist_ok=True)
    df = pd.read_parquet(GOLD)
    have_food = "z_food_cpi" in df and df["z_food_cpi"].notna().sum() > 200
    irf, tests = [], []
    for spec in specs(have_food):
        irf.append(lp.estimate(df, spec, sims=2_000)["table"])
        y, X = lp.design(df, spec, H_TEST)
        t = [(f"P_{c}", f"pos_{c}") for c in S1_DRIVERS] + [(f"A_{c}", f"pos_{c}-neg_{c}") for c in S1_DRIVERS]
        r = mtest.romano_wolf([(y, X, t)], draws=2_000, block=24)
        tests.append(r.assign(spec=spec.name, n=len(y), first=str(X.index.min().date()), last=str(X.index.max().date())))
    irf, tests = pd.concat(irf), pd.concat(tests)
    irf.to_csv(OUTC / "irf.csv", index=False)
    tests.to_csv(OUTC / "tests_h12.csv", index=False)
    pick = lambda s: (tests[(tests.spec == s) & (tests.test == "P_c_oil")].iloc[0]
                      if (tests.spec == s).any() else None)
    v = verdict(pick("C1_S1_pre_break"), pick("C2_S1_relative_to_food"))
    meta = {"run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "food_cpi_available": bool(have_food), "verdict": v}
    (OUTC / "run_meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    L = ["# Oil check results (generated, do not edit)\n", f"Run {meta['run_utc']}. Rule fixed in docs/deviations.md.\n",
         f"**Verdict by the pre-set rule:** {v}\n",
         "| Spec | n | Sample (regressor months) | Test | Estimate | SE (HC1) | t | p bootstrap |",
         "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in tests.itertuples():
        L.append(f"| {r.spec} | {r.n} | {r.first} to {r.last} | {r.test} | {r.estimate:.3f} | {r.se_hc1:.3f} | {r.t:.2f} | {r.p_boot_single:.3f} |")
    if not have_food:
        L.append("\nC2 and C3 not run: run `python -m fizz.fetch_one CUUR0000SAF11`, then `python -m fizz.build`.")
    (OUTC / "RESULTS_OIL.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print((OUTC / "RESULTS_OIL.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
