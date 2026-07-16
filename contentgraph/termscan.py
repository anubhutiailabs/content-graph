"""Repo-wide search for a term, with an allowlist for lines that legitimately
keep it. Built to answer one question honestly: after a terminology fix or a
factual correction, does the term still appear anywhere it shouldn't?

Scans the whole tree by default — not "files I remember touching" — because
that's precisely the distinction that matters: a scoped fix looks complete
right up until someone greps the rest of the repo.
"""

import re
from dataclasses import dataclass
from pathlib import Path

from .walk import walk_repo_files

DEFAULT_SUFFIXES = {".md", ".py", ".html", ".svg", ".txt", ".json", ".js", ".ts", ".yaml", ".yml"}


@dataclass
class TermHit:
    file: str
    line: int
    snippet: str


def term_scan(root: Path, term: str, allow_patterns=None, suffixes=None, context_chars=60):
    term_re = re.compile(re.escape(term), re.IGNORECASE)
    allow_res = [re.compile(a, re.IGNORECASE) for a in (allow_patterns or [])]
    hits = []
    for f in walk_repo_files(root, suffixes=suffixes or DEFAULT_SUFFIXES):
        try:
            text = f.read_text(errors="replace")
        except Exception:
            continue
        for i, line in enumerate(text.splitlines(), start=1):
            m = term_re.search(line)
            if not m:
                continue
            if any(a.search(line) for a in allow_res):
                continue
            start = max(0, m.start() - context_chars)
            end = min(len(line), m.end() + context_chars)
            snippet = line[start:end].strip()
            prefix = "…" if start > 0 else ""
            suffix = "…" if end < len(line) else ""
            hits.append(TermHit(str(f.relative_to(root)), i, f"{prefix}{snippet}{suffix}"))
    return hits
