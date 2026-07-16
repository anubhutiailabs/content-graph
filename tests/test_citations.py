from pathlib import Path

from contentgraph.citations import check_citations

FIXTURE = Path(__file__).parent / "fixtures" / "basic_repo"


def test_real_and_glob_citations_pass():
    checked, problems = check_citations(FIXTURE, ["docs"])
    broken_refs = {p.reference for p in problems}
    assert "notes/01-first.json" not in broken_refs
    assert "notes/*.log" not in broken_refs


def test_plain_broken_citation_is_caught():
    checked, problems = check_citations(FIXTURE, ["docs"])
    broken_refs = {p.reference for p in problems}
    assert "notes/does-not-exist.json" in broken_refs


def test_brace_expansion_expands_and_checks_each_branch():
    checked, problems = check_citations(FIXTURE, ["docs"])
    broken_refs = {p.reference for p in problems}
    # a and b exist, c doesn't -> only the c branch should be reported broken
    assert "notes/a-brace.json" not in broken_refs
    assert "notes/b-brace.json" not in broken_refs
    assert "notes/c-brace.json" in broken_refs


def test_does_not_misparse_version_numbers_as_truncated_extensions():
    # regression test: a brace-expression containing a version-like "2.5"
    # must expand to its full branches, not backtrack into a bogus
    # "notes/Qwen2" + ".5" partial match
    checked, problems = check_citations(FIXTURE, ["docs"])
    broken_refs = {p.reference for p in problems}
    assert "notes/Qwen2.5-7B-Instruct-short-ctx8192.json" in broken_refs
    assert "notes/Qwen2.5-7B-Instruct-long-ctx8192.json" in broken_refs
    assert "notes/Qwen2.5" not in broken_refs
