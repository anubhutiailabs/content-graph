from pathlib import Path

from contentgraph.termscan import term_scan

FIXTURE = Path(__file__).parent / "fixtures" / "basic_repo"


def test_finds_unallowlisted_mention():
    hits = term_scan(FIXTURE, "widget")
    assert any(h.file == "readme.md" for h in hits)


def test_allowlist_suppresses_matching_lines():
    hits = term_scan(FIXTURE, "widget", allow_patterns=["widget-legacy"])
    # the allowlisted line mentions "widget-legacy"; the plain-prose "widget"
    # sentence is on the same line in this fixture, so allowlisting the whole
    # line suppresses both — confirms allow_patterns matches by line, not term
    assert not any(h.file == "readme.md" and "preserved slug" in h.snippet for h in hits)


def test_no_hits_when_term_absent():
    hits = term_scan(FIXTURE, "zzz_not_present_anywhere")
    assert hits == []


def test_every_occurrence_on_a_line_is_reported():
    hits = term_scan(FIXTURE, "gadget")
    assert len([h for h in hits if h.file == "notes/twice.txt"]) == 2
