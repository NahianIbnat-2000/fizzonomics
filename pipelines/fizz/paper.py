"""Build and publish the research report in one command.

Steps: sync version copies -> regenerate tables, figures and numbers -> compile with XeLaTeX and Biber (latexmk) ->
stamp (records the sources hash and LaTeX labels, copies the PDF to the website) -> clean LaTeX files ->
export website JSON and the manifest -> run the consistency, version and link checks.

Usage, from pipelines/:   python -m fizz.paper
Needs a TeX distribution with latexmk, XeLaTeX and Biber (TeX Live or MiKTeX) and the Times New Roman font.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys

from . import versions
from .net import ROOT

PAPER = ROOT / "research" / "paper"


def run(cmd, cwd, env=None):
    print("$", " ".join(map(str, cmd)))
    r = subprocess.run(cmd, cwd=cwd, env=env)
    if r.returncode:
        sys.exit(r.returncode)


def main() -> None:
    if not shutil.which("latexmk"):
        sys.exit("latexmk not found: install TeX Live or MiKTeX (with XeLaTeX and Biber), or compile main.tex on Overleaf, "
                 "copy main.pdf and main.aux back to research/paper/ and run `python research/paper/stamp.py`.")
    versions.sync()
    env = os.environ | {"MPLBACKEND": "Agg"}
    run([sys.executable, str(PAPER / "make_assets.py")], ROOT, env)
    run(["latexmk", "-xelatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"], PAPER)
    run([sys.executable, str(PAPER / "stamp.py")], ROOT)
    run(["latexmk", "-c", "main.tex"], PAPER)
    run([sys.executable, "-m", "fizz.publish"], ROOT / "pipelines", env)
    run([sys.executable, "-m", "pytest", "-q", "tests/test_versions.py"], ROOT)


if __name__ == "__main__":
    main()
