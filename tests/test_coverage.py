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


def test_nested_primary_files_are_scanned():
    # docs/nested/06-nested.md has no companion; a non-recursive scan never
    # sees it at all, so it can't be reported as a gap
    result = check_coverage(FIXTURE, "docs", "threads")
    assert "docs/nested/06-nested.md" in result.uncovered


def test_link_pattern_with_regex_quantifier_does_not_crash():
    # a regex quantifier like \d{2} must survive placeholder substitution
    # instead of being read as a str.format field
    pattern = r"pulled from ((?:{primary}|{secondary})/(\d{2}))"
    result = check_coverage(FIXTURE, "docs", "threads", link_pattern=pattern)
    assert "docs/02-second.md" in result.covered
