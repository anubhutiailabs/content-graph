"""Verify every path-like reference in a set of source files resolves to a
real file (or, for a glob pattern, at least one real match).

Zero-config by default: instead of a hardcoded list of "known" folder
prefixes, this treats every real top-level directory in the repo as a valid
prefix and matches on those — so it adapts to whatever structure the repo
actually has instead of needing a config file per project.
"""

import glob as globmod
import re
from dataclasses import dataclass
from pathlib import Path

from .walk import top_level_dirs

# A path segment is word chars, dot, dash, glob '*', and shell-style brace
# lists ({a,b,c}) — this repo's own citations use both "results/*-x.json"
# and "results/{a,b,c}-x.json" to mean "these N files". Braces/commas have
# to be in the segment class or the regex backtracks into the middle of a
# version-like "2.5" and reports a bogus truncated match (real bug, caught
# by dogfooding this tool against its own source corpus).
_SEGMENT = r"[A-Za-z0-9._\-\*{},]+"


@dataclass
class BrokenCitation:
    source_file: str
    reference: str
    reason: str


def _build_path_re(prefixes):
    if not prefixes:
        # an empty alternation would match any absolute-looking path like
        # /etc/hosts.txt; match nothing instead
        return re.compile(r"(?!)")
    # Longest-first so "llm-battle/results" matches before the bare "results"
    # alternative would truncate it — same class of mid-path truncation bug
    # as the brace/version issue above, different cause.
    ordered = sorted(prefixes, key=len, reverse=True)
    alternation = "|".join(re.escape(p) for p in ordered)
    return re.compile(
        r"(?<![\w/-])"  # never start mid-path
        rf"(?:{alternation})/{_SEGMENT}(?:/{_SEGMENT})*"
        r"\.[A-Za-z0-9]+"
        # the extension must actually end here, not continue mid-name — but a
        # period is only a continuation when a word char follows ("Qwen2" +
        # ".5"); a bare "data/foo.json." is sentence punctuation and the
        # reference before it must still be checked
        r"(?![\w\-{}]|\.\w)"
    )


def _expand_braces(ref: str):
    """'results/{a,b}-x.json' -> ['results/a-x.json', 'results/b-x.json'].
    Only handles one non-nested brace group, which covers every real citation
    style seen so far; a ref with no braces expands to itself unchanged."""
    m = re.search(r"\{([^{}]+)\}", ref)
    if not m:
        return [ref]
    options = m.group(1).split(",")
    return [ref[:m.start()] + opt + ref[m.end():] for opt in options]


def check_citations(root: Path, source_dirs, extra_prefixes=None, file_suffix=".md"):
    """Scans every file in source_dirs (relative to root) for path-like
    references and checks each one resolves. A glob ('*') reference passes if
    at least one file matches; a brace-list ({a,b,c}) reference expands and
    requires every branch to resolve, since each branch names a specific file
    rather than a wildcard. extra_prefixes adds recognized prefixes beyond the
    auto-detected top-level directories (useful for nested locations like
    "pkg/results" that aren't themselves top-level).

    Returns (checked_count, list[BrokenCitation]).
    """
    prefixes = top_level_dirs(root) | set(extra_prefixes or [])
    path_re = _build_path_re(prefixes)

    problems = []
    checked = 0
    for folder in source_dirs:
        folder_path = root / folder
        if not folder_path.exists():
            continue
        for f in sorted(folder_path.rglob(f"*{file_suffix}")):
            text = f.read_text(errors="replace")
            refs = set(path_re.findall(text))
            for ref in refs:
                checked += 1
                for branch in _expand_braces(ref):
                    if "*" in branch:
                        if not globmod.glob(str(root / branch)):
                            problems.append(BrokenCitation(str(f.relative_to(root)), branch, "no file matches glob"))
                    elif not (root / branch).exists():
                        problems.append(BrokenCitation(str(f.relative_to(root)), branch, "file does not exist"))
    return checked, problems
