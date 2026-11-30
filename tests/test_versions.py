"""Version numbers, report title and PDF name must agree everywhere (single sources: research/versions.yaml,
research/paper/VERSION, research/release.yaml). Fix with `python -m fizz.versions sync` from pipelines/."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipelines"))
from fizz import versions  # noqa: E402


def test_all_version_references_agree():
    problems = versions.check()
    assert not problems, "\n".join(problems)


def test_apa_title_is_sentence_case():
    m = {"paper": {"title_main": "From Sugar to Shelves", "title_sub": "Commodity Price Transmission in the US Soft Drink Industry"}}
    assert versions.apa_title(m) == "From Sugar to Shelves: Commodity price transmission in the US soft drink industry"
