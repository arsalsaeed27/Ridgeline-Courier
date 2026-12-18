"""Key numbers and the stamp check: the quoted numbers match their sources, and the stamp check
really fails on an unstamped output (it is not just passing by accident)."""
import pytest

from oel.experiments import key_numbers as K
from oel.stamp import stamp


def test_every_quoted_number_matches_its_source():
    table = K.check(None)
    assert len(table) > 0
    assert table.quoted_in_section.all(), table[~table.quoted_in_section]


def test_the_repository_passes_the_stamp_check():
    assert K.stamp_failures() == []


def test_the_stamp_check_fails_on_an_unstamped_output(tmp_path, monkeypatch):
    results = tmp_path / "results"
    (results / "tables").mkdir(parents=True)
    (results / "tables" / "bare.csv").write_text("a,b\n1,2\n", encoding="utf-8")       # no stamp
    good = results / "tables" / "good.csv"
    good.write_text(f"# {stamp()}\na,b\n", encoding="utf-8")
    report = tmp_path / "report"
    report.mkdir()
    (report / "x.md").write_text("no stamp here", encoding="utf-8")
    monkeypatch.setattr(K, "RESULTS_DIR", results)
    monkeypatch.setattr(K, "MANIFEST", results / "manifest.json")
    monkeypatch.setattr(K, "REPORT", report)
    bad = K.stamp_failures()
    assert "tables/bare.csv" in bad and "tables/good.csv" not in bad
    assert "report/sections/x.md" in bad
