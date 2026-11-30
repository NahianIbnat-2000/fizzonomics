"""Record which paper sources a compiled PDF was built from, and publish it to the website.

Run after compiling main.tex (XeLaTeX + Biber, e.g. latexmk -xelatex main.tex or Overleaf):
    python research/paper/stamp.py
Writes research/paper/BUILD.json and copies main.pdf to website/public/papers/. The deploy workflow
fails if the sources change without a new stamp, so the site cannot serve an outdated paper.
"""
import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipelines"))
from fizz.manifest import combined, paper_inputs, sha  # noqa: E402

P = ROOT / "research" / "paper"
pdf = P / "main.pdf"
if not pdf.exists():
    raise SystemExit("research/paper/main.pdf not found: compile main.tex first")
dst = ROOT / "website" / "public" / "papers" / "Ibnat_From_Sugar_to_Shareholders_report.pdf"
dst.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(pdf, dst)
build = {"version": (P / "VERSION").read_text(encoding="utf-8").strip(), "inputs_sha256": combined(paper_inputs()),
         "pdf_sha256": sha(pdf), "stamped_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
(P / "BUILD.json").write_text(json.dumps(build, indent=1), encoding="utf-8")
print("stamped paper", build["version"], "inputs", build["inputs_sha256"][:12], "pdf", build["pdf_sha256"][:12])
