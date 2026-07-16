from pathlib import Path

from contentgraph.coverage import check_coverage

FIXTURE = Path(__file__).parent / "fixtures" / "basic_repo"


def test_slug_match_counts_as_coverage():
    result = check_coverage(FIXTURE, "docs", "threads")
    assert "docs/01-first.md" in result.covered


def test_explicit_pulled_from_citation_counts_as_coverage():
    result = check_coverage(FIXTURE, "docs", "threads")
    assert "docs/02-second.md" in result.covered


def test_superseded_is_skipped_not_reported_as_a_gap():
    result = check_coverage(FIXTURE, "docs", "threads")
    assert "docs/03-superseded.md" not in result.uncovered
    assert any(rel == "docs/03-superseded.md" for rel, _ in result.skipped)


def test_real_gap_is_reported():
    result = check_coverage(FIXTURE, "docs", "threads")
    assert "docs/04-nocoverage.md" in result.uncovered


def test_empty_skip_pattern_disables_superseded_handling():
    result = check_coverage(FIXTURE, "docs", "threads", skip_pattern="")
    assert "docs/03-superseded.md" in result.uncovered
    assert result.skipped == []
