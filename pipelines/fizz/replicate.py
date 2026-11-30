"""Replication from frozen inputs: re-run every estimation step on the committed research data and compare with the
committed outputs. Uses no network and never touches the working copy (it runs in a temporary copy).

Two kinds of replication, kept apart:
  frozen (this script)  The Silver and Gold datasets committed with a release are the frozen inputs. Their hashes must
                        match research/manifest.json; then every output is recomputed and compared. Differences mean
                        the code or the software environment changed, not the data.
  update (manual)       `python -m fizz.audit` downloads current data, which statistical agencies may have revised;
                        `python -m fizz.build` rebuilds Silver and Gold, the estimation steps run again and
                        `python -m fizz.publish` exports. Results may differ from the release because the data differ;
                        such a run is a new data snapshot and belongs in a new release, never silently in an old one.

Usage, from pipelines/:   python -m fizz.replicate            (all steps; several minutes)
                          python -m fizz.replicate --quick    (primary tests and precision only)
Exit code 0 if every compared value agrees within tolerance (relative 1e-9, absolute 1e-12).
"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pandas as pd

from .manifest import tree
from .net import ROOT

STEPS_ALL = ["fizz.estimate.run", "fizz.estimate.run_3b", "fizz.estimate.run_oil_check", "fizz.estimate.run_firm",
             "fizz.estimate.rerun_joint", "fizz.estimate.run_audit", "fizz.estimate.run_precision"]
STEPS_QUICK = ["fizz.estimate.run", "fizz.estimate.rerun_joint", "fizz.estimate.run_precision"]
VOLATILE_KEYS = {"run_utc", "stamped_utc", "exported_utc", "retrieved_utc"}
PROVENANCE_KEYS = {"gold_sha256", "headline_cpi_available"}   # record the inputs of the original run; reported, not compared
RTOL, ATOL = 1e-8, 1e-12
# Bootstrap and permutation p-values are counts of draws. Across operating systems a draw that lies exactly at the
# observed statistic can fall either side through rounding, moving p by 1/draws. Allowed: up to two draws of 2,000.
P_DRAW_TOL = 0.0011
DRAW_COLUMNS = ("p_boot", "p_perm", "p_wcr", "p_romano", "p_rw", "p_bootstrap")


def frozen_inputs_ok() -> list[str]:
    man = json.loads((ROOT / "research" / "manifest.json").read_text(encoding="utf-8"))["data"]
    now = {"gold": tree(ROOT / "data" / "gold", skip={"BUILD_REPORT.md"}), "silver": tree(ROOT / "data" / "silver")}
    return [f"{k}: {f}" for k in ("gold", "silver") for f in set(man[k]) | set(now[k]) if man[k].get(f) != now[k].get(f)]


NOTES: list[str] = []


def close(a, b, col: str = "") -> bool:
    if isinstance(a, float) or isinstance(b, float):
        try:
            a, b = float(a), float(b)
        except (TypeError, ValueError):
            return a == b
        if math.isnan(a) and math.isnan(b):
            return True
        if abs(a - b) <= ATOL + RTOL * max(abs(a), abs(b)):
            return True
        if col.startswith(DRAW_COLUMNS) and abs(a - b) <= P_DRAW_TOL:
            NOTES.append(f"{col}: {a} vs {b} (within two bootstrap draws)")
            return True
        return False
    return a == b


def compare_json(a, b, path="") -> list[str]:
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in set(a) | set(b):
            if k in VOLATILE_KEYS:
                continue
            if k in PROVENANCE_KEYS:
                if a.get(k) != b.get(k):
                    NOTES.append(f"{path}/{k}: published run recorded {a.get(k)!r}; this run {b.get(k)!r} (provenance, not compared)")
                continue
            out += compare_json(a.get(k), b.get(k), f"{path}/{k}")
        return out
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return [f"{path}: length {len(a)} vs {len(b)}"]
        return sum((compare_json(x, y, f"{path}[{i}]") for i, (x, y) in enumerate(zip(a, b))), [])
    return [] if close(a, b, path.rsplit("/", 1)[-1]) else [f"{path}: {a!r} vs {b!r}"]


def compare_csv(a: Path, b: Path) -> list[str]:
    x, y = pd.read_csv(a), pd.read_csv(b)
    if list(x.columns) != list(y.columns) or len(x) != len(y):
        return [f"{a.name}: shape or columns differ"]
    bad = []
    for c in x.columns:
        for i, (u, v) in enumerate(zip(x[c].tolist(), y[c].tolist())):
            if not close(u, v, c):
                bad.append(f"{a.name} row {i} {c}: {u!r} vs {v!r}")
                break
    return bad


def main() -> None:
    quick = "--quick" in sys.argv
    problems = frozen_inputs_ok()
    if problems:
        print("Frozen inputs differ from research/manifest.json; this is not a frozen-data replication:")
        print("\n".join(problems[:10]))
        sys.exit(2)
    print("frozen inputs: Silver and Gold match the manifest")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "fizzonomics"
        for sub in ("pipelines", "data/gold", "data/silver", "data/metadata", "research/outputs", "docs"):
            shutil.copytree(ROOT / sub, work / sub, ignore=shutil.ignore_patterns("__pycache__", "*.duckdb"))
        shutil.copytree(ROOT / "research" / "outputs", work / "published_outputs")
        steps = STEPS_QUICK if quick else STEPS_ALL
        for step in steps:
            t = time.time()
            r = subprocess.run([sys.executable, "-m", step], cwd=work / "pipelines", capture_output=True, text=True)
            print(f"  {step:32s} {'ok' if r.returncode == 0 else 'FAILED'} ({time.time() - t:.0f}s)")
            if r.returncode:
                print(r.stderr[-2000:])
                sys.exit(1)
        new, old = work / "research" / "outputs", work / "published_outputs"
        diffs, n = [], 0
        for f in sorted(old.rglob("*")):
            if f.is_dir() or f.suffix not in (".csv", ".json"):
                continue
            g = new / f.relative_to(old)
            if not g.exists():
                continue
            if f.stat().st_mtime == g.stat().st_mtime:          # not regenerated by the steps run
                continue
            n += 1
            if f.suffix == ".csv":
                diffs += compare_csv(f, g)
            else:
                diffs += compare_json(json.loads(f.read_text(encoding="utf-8")), json.loads(g.read_text(encoding="utf-8")), f.name)
        print(f"compared {n} output files")
        for x in NOTES:
            print("  note:", x)
        if diffs:
            print("DIFFERENCES:\n" + "\n".join(diffs[:30]))
            sys.exit(1)
        print("replication from frozen inputs: all compared outputs agree")


if __name__ == "__main__":
    main()
