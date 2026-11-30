"""Recompute only the joint (multi-horizon) inference outputs after the 2026-12-01 scaling fix.

Rewrites lp_bands.json, joint_wald_asymmetry.csv and the joint keys of diagnostics.json.
Pointwise estimates, standard errors and the Romano-Wolf tests do not use these objects and are
not touched. Usage, from pipelines/:   python -m fizz.estimate.rerun_joint
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from scipy import stats

from . import lp
from .run import GOLD, H_TEST, OUT, PRIMARY, S1_DRIVERS


def main() -> None:
    df = pd.read_parquet(GOLD)
    irf, bands, infl = {}, {}, {}
    for key, spec in PRIMARY.items():
        out = lp.estimate(df, spec)
        irf[key], bands[spec.name], infl[key] = out["table"], out["bands"], out["influence"]
    jw = []
    for key in ("S1", "S2"):
        t = irf[key]
        for c in PRIMARY[key].drivers:
            r = t[(t.driver == c) & (t.h <= H_TEST)].sort_values("h")
            W, k = lp.joint_wald(infl[key], f"theta_{c}", list(r.h), r.theta.to_numpy())
            jw.append({"spec": PRIMARY[key].name, "driver": c, "wald": W, "df": k, "p": float(1 - stats.chi2.cdf(W, k))})
    diag = json.loads((OUT / "diagnostics.json").read_text(encoding="utf-8"))
    diag["joint_cov_condition_number"], diag["se_ratio_jointHAC_to_HC1_h12"] = {}, {}
    diag["joint_cov_audit"] = []
    t1 = irf["S1"]
    for c in S1_DRIVERS:
        r12 = t1[(t1.driver == c) & (t1.h == H_TEST)].iloc[0]
        for bw in (13, 25, 37):
            Om, hs = lp.stacked_cov(infl["S1"], f"theta_{c}", list(range(H_TEST + 1)), bw)
            w = np.linalg.eigvalsh((Om + Om.T) / 2)
            ratio = float(np.sqrt(Om[-1, -1]) / r12.se_theta)
            diag["joint_cov_audit"].append({"driver": c, "bandwidth": bw, "rank": int(np.linalg.matrix_rank(Om)), "dim": len(hs),
                                            "min_eigenvalue": float(w.min()), "condition_number": float(w.max() / w.min()),
                                            "positive_definite": bool(w.min() > 0), "se_ratio_joint_to_hc1_h12": ratio})
            if bw == 25:
                diag["joint_cov_condition_number"][c] = float(w.max() / w.min())
                diag["se_ratio_jointHAC_to_HC1_h12"][c] = ratio
    diag["joint_scaling_note"] = "Influence functions scaled by sqrt(n/(n-k)) from 2026-12-01 (deviations log)."
    (OUT / "lp_bands.json").write_text(json.dumps(bands, indent=1), encoding="utf-8")
    pd.DataFrame(jw).to_csv(OUT / "joint_wald_asymmetry.csv", index=False)
    (OUT / "diagnostics.json").write_text(json.dumps(diag, indent=1), encoding="utf-8")
    print(pd.DataFrame(jw).round(4).to_string(index=False))
    print(pd.DataFrame(diag["joint_cov_audit"]).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
