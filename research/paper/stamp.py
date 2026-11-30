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
# Labels: number, page and PDF anchor of every table, figure, section and appendix, read from the LaTeX aux file of
# this compile, so links from the website always point at the right place in this PDF.
aux = P / "main.aux"
if not aux.exists():
    raise SystemExit("research/paper/main.aux not found: run stamp.py right after compiling, before cleaning auxiliary files")
import re  # noqa: E402
labels = {}
for m in re.finditer(r"\\newlabel\{((?:tab|fig|sec|app):[^}@]+)\}\{\{([^}]*)\}\{([^}]*)\}\{.*?\}\{([^}]*)\}\{\}\}",
                     aux.read_text(encoding="utf-8")):
    kind = {"tab": "Table", "fig": "Figure", "sec": "Section", "app": "Appendix"}[m.group(1).split(":")[0]]
    labels[m.group(1)] = {"ref": f"{kind} {m.group(2)}", "page": int(m.group(3)), "dest": m.group(4)}
(P / "labels.json").write_text(json.dumps(labels, indent=1, sort_keys=True), encoding="utf-8")
build = {"version": (P / "VERSION").read_text(encoding="utf-8").strip(), "inputs_sha256": combined(paper_inputs()),
         "pdf_sha256": sha(pdf), "labels_sha256": sha(P / "labels.json"), "stamped_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
(P / "BUILD.json").write_text(json.dumps(build, indent=1), encoding="utf-8")
print("stamped paper", build["version"], "inputs", build["inputs_sha256"][:12], "pdf", build["pdf_sha256"][:12])
