"""One command after any estimation run: export website JSON, regenerate paper tables and figures, write the manifest.

Usage, from pipelines/:   python -m fizz.publish
If the paper tables changed, recompile research/paper/main.tex and run `python research/paper/stamp.py`, then run this again.
"""
import runpy
import subprocess
import sys

from . import export_site, manifest
from .net import ROOT


def main() -> None:
    export_site.main()
    subprocess.run([sys.executable, str(ROOT / "research" / "paper" / "make_assets.py")], check=True)
    manifest.main()
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", str(ROOT / "tests" / "test_consistency.py")], cwd=ROOT)
    if r.returncode:
        print("\nConsistency checks failed. If paper tables changed: recompile the paper, run python research/paper/stamp.py, "
              "then python -m fizz.publish again.")
        sys.exit(r.returncode)


if __name__ == "__main__":
    main()
