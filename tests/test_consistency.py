"""Cross-platform consistency: research outputs, website JSON, paper tables, the served PDF and the manifest
must agree. The deploy workflow runs these before building the site, so an inconsistent state cannot publish.
How to fix a failure: run `python -m fizz.publish` (pipelines/), recompile the paper if its tables changed,
then `python research/paper/stamp.py` and `python -m fizz.manifest`."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipelines"))
pytestmark = pytest.mark.skipif(not (ROOT / "research" / "outputs" / "primary_tests.csv").exists(),
                                reason="no estimation outputs in this checkout")


def test_website_json_matches_outputs():
    from fizz import export_site as ex
    files = ex.build_files()
    for name, obj in files.items():
        if name == "meta.json":
            continue
        committed = (ex.RES / name).read_text(encoding="utf-8")
        assert committed == ex.serialise(obj), f"website/public/data/results/{name} is stale: run python -m fizz.export_site"


def test_paper_tables_match_outputs(tmp_path):
    env = os.environ | {"FIZZ_PAPER_TABLES": str(tmp_path), "MPLBACKEND": "Agg"}
    code = ("import runpy,sys; sys.argv=['x']; g=runpy.run_path('research/paper/make_assets.py', run_name='lib');"
            "[g[f]() for f in ('tab_descriptive','tab_primary','tab_robust','tab_breaks','tab_oilcheck','tab_nardl','tab_firm','tab_parsimonious','numbers')]")
    subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, check=True)
    committed = ROOT / "research" / "paper" / "tables"
    for f in sorted(tmp_path.glob("*.tex")):
        assert (committed / f.name).read_text(encoding="utf-8") == f.read_text(encoding="utf-8"), f"paper table {f.name} differs from outputs: rerun make_assets and recompile"


def test_paper_pdf_built_from_current_sources_and_served():
    from fizz.manifest import combined, paper_inputs, sha
    P = ROOT / "research" / "paper"
    build = json.loads((P / "BUILD.json").read_text(encoding="utf-8"))
    assert build["inputs_sha256"] == combined(paper_inputs()), "paper sources changed since the PDF was compiled and stamped"
    assert build["pdf_sha256"] == sha(P / "main.pdf"), "research/paper/main.pdf is not the stamped PDF"
    assert sha(ROOT / "website" / "public" / "papers" / "Ibnat_From_Sugar_to_Shareholders_report.pdf") == build["pdf_sha256"], \
        "the website serves a different PDF from the stamped one"
    assert build["version"] == (P / "VERSION").read_text(encoding="utf-8").strip()
    assert build.get("labels_sha256") == sha(P / "labels.json"), "research/paper/labels.json is not from the stamped compile"


def test_paper_links_point_at_real_pdf_anchors():
    """Every table, figure and section label the website links to must exist as a named destination in the served PDF."""
    from pypdf import PdfReader
    labels = json.loads((ROOT / "research" / "paper" / "labels.json").read_text(encoding="utf-8"))
    dests = set(PdfReader(ROOT / "website" / "public" / "papers" / "Ibnat_From_Sugar_to_Shareholders_report.pdf").named_destinations)
    missing = sorted(k for k, v in labels.items() if v["dest"] not in dests)
    assert not missing, f"labels without a PDF anchor: {missing}"


def test_manifest_is_current():
    from fizz import manifest
    committed = json.loads((ROOT / "research" / "manifest.json").read_text(encoding="utf-8"))
    current = manifest.build()
    for key in ("data", "plan", "estimation_config", "outputs", "website_data", "paper"):
        assert committed[key] == current[key], f"research/manifest.json section '{key}' is stale: run python -m fizz.manifest"


def test_claim_verdicts_follow_the_outputs():
    from fizz import evidence
    for c in evidence.build()["claims"]:
        assert c["verdict"]["key"] == c["expect"], f"claim {c['id']}: wording expects '{c['expect']}' but outputs give '{c['verdict']['key']}'"


def test_sample_sizes_agree_across_outputs():
    import pandas as pd
    out = ROOT / "research" / "outputs"
    p = pd.read_csv(out / "primary_tests.csv").set_index("test")
    irf = pd.read_csv(out / "lp_irf.csv")
    n1 = int(irf[(irf.spec == "S1_primary") & (irf.h == 12)].n.iloc[0])
    n2 = int(irf[(irf.spec == "S2_primary") & (irf.h == 12)].n.iloc[0])
    assert all(p.loc[t, "n"] == n1 for t in p.index if t[0] in "PA")
    assert all(p.loc[t, "n"] == n2 for t in p.index if t.startswith("S"))
