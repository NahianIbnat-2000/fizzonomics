"""Research build manifest: hashes tying data, code configuration, outputs, website JSON and paper together.

Usage, from pipelines/:   python -m fizz.manifest          (writes research/manifest.json)
The deploy workflow recomputes the same fields and fails if they differ from the committed manifest.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path

import pandas as pd

from .net import ROOT

VOLATILE = {"meta.json", "manifest.json"}   # export timestamp; the manifest cannot hash itself


TEXT = {".tex", ".bib", ".md", ".yaml", ".yml", ".json", ".csv", ".txt", ".cff", ".html", ".svg"}


def sha(p: Path) -> str:
    """SHA-256 of a file. Text files are hashed with LF line endings, so a Windows checkout (CRLF) gives the same hash as CI."""
    b = p.read_bytes()
    if p.suffix.lower() in TEXT:
        b = b.replace(b"\r\n", b"\n")
    return hashlib.sha256(b).hexdigest()


LOCAL_ONLY = {".duckdb", ".wal", ".pyc", ".tmp"}   # git-ignored files that exist only on the machine that built them


def tree(folder: Path, skip: set[str] = frozenset()) -> dict[str, str]:
    return {str(p.relative_to(ROOT)).replace("\\", "/"): sha(p)
            for p in sorted(folder.rglob("*"))
            if p.is_file() and p.name not in skip and p.suffix.lower() not in LOCAL_ONLY and p.name != ".DS_Store"}


def combined(d: dict[str, str]) -> str:
    return hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()


def paper_inputs() -> dict[str, str]:
    P = ROOT / "research" / "paper"
    files = [P / "main.tex", P / "preamble.tex", P / "references.bib", P / "VERSION"] + sorted((P / "tables").glob("*.tex"))
    return {str(f.relative_to(ROOT)).replace("\\", "/"): sha(f) for f in files}


def git_commit() -> str | None:
    if os.environ.get("GITHUB_SHA"):
        return os.environ["GITHUB_SHA"]
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return None


def build() -> dict:
    silver = pd.read_parquet(ROOT / "data" / "silver" / "prices_monthly_long.parquet", columns=["raw_file", "raw_sha256"])
    raw = sorted(set(map(tuple, silver.drop_duplicates().to_numpy().tolist())))
    outputs = tree(ROOT / "research" / "outputs")
    site = tree(ROOT / "website" / "public" / "data", skip=VOLATILE)
    P = ROOT / "research" / "paper"
    build_json = json.loads((P / "BUILD.json").read_text(encoding="utf-8")) if (P / "BUILD.json").exists() else None
    from .versions import load as load_versions, site_pdf
    pdf_site = site_pdf()
    run_meta = json.loads((ROOT / "research" / "outputs" / "run_meta.json").read_text(encoding="utf-8"))
    return {
        "data": {
            "gold": tree(ROOT / "data" / "gold", skip={"BUILD_REPORT.md"}),
            "silver": tree(ROOT / "data" / "silver"),
            "registry_sha256": sha(ROOT / "data" / "metadata" / "registry.yaml"),
            "raw_source_files": len(raw),
            "raw_sources_sha256": combined({f: h for f, h in raw}),
            "snapshot_id": sha(ROOT / "data" / "gold" / "price_chain_monthly.parquet")[:12],
        },
        "plan": {"analysis_plan_sha256": sha(ROOT / "docs" / "analysis-plan.md"),
                 "deviations_sha256": sha(ROOT / "docs" / "deviations.md"),
                 "claims_sha256": sha(ROOT / "research" / "claims.yaml")},
        "estimation_config": {"primary_specs": run_meta.get("primary_specs"), "h_test": run_meta.get("h_test"),
                              "gold_sha256_at_estimation": run_meta.get("gold_sha256")},
        "outputs": {"files": outputs, "combined_sha256": combined(outputs)},
        "website_data": {"files": site, "combined_sha256": combined(site)},
        "release": load_versions()["release"],
        "paper": {"version": (P / "VERSION").read_text(encoding="utf-8").strip(),
                  "inputs_sha256": combined(paper_inputs()),
                  "pdf_sha256": sha(P / "main.pdf") if (P / "main.pdf").exists() else None,
                  "site_pdf_sha256": sha(pdf_site) if pdf_site.exists() else None,
                  "build": build_json},
    }


def main() -> None:
    m = build()
    m["generated_at_commit"] = git_commit()
    (ROOT / "research" / "manifest.json").write_text(json.dumps(m, indent=1, sort_keys=True), encoding="utf-8")
    site_copy = {k: m[k] for k in ("release", "data", "plan", "estimation_config", "paper")} | {
        "outputs_combined_sha256": m["outputs"]["combined_sha256"], "generated_at_commit": m["generated_at_commit"]}
    (ROOT / "website" / "public" / "data" / "manifest.json").write_text(json.dumps(site_copy, indent=1, sort_keys=True), encoding="utf-8")
    print("manifest written; data snapshot", m["data"]["snapshot_id"], "outputs", m["outputs"]["combined_sha256"][:12],
          "paper", m["paper"]["version"])


if __name__ == "__main__":
    main()
