"""Check that every file in a "primary" folder has at least one companion in
a "secondary" folder — a content piece with no thread drafted from it, a spec
with no test written against it, a changelog entry with no release note.

Three ways a companion gets recognized, checked in order:
  1. secondary file's text matches `link_pattern` (default: "pulled from
     {secondary}/<number>[-slug][.md]" — override for your own convention)
  2. identical filename slug (leading "NN-" stripped) between the two files —
     catches companions that cite a shared external source independently
     rather than citing each other
  3. (not automatic) — anything neither of the above catches is a real gap

A `skip_pattern` (default: matches "**Status:** SUPERSEDED" markers) excludes
primary files that explicitly say they've been retired/merged elsewhere —
those aren't gaps, and reporting them as gaps produces exactly the kind of
false positive that makes a linter get ignored.
"""

import re
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_LINK_PATTERN = r"pulled from ((?:{primary}|{secondary})/(\d+)(?:-[\w.\-]+\.md)?)"
DEFAULT_SKIP_PATTERN = r"\*\*Status:\*\*\s*SUPERSEDED"


@dataclass
class CoverageResult:
    covered: dict  # primary relpath -> [companion relpaths]
    uncovered: list
    skipped: list  # (relpath, reason) for files excluded via skip_pattern


def _slug(path: Path) -> str:
    return re.sub(r"^\d+-", "", path.stem)


def check_coverage(root: Path, primary: str, secondary: str,
                    link_pattern: str = None, skip_pattern: str = None,
                    file_suffix=".md"):
    """skip_pattern=None uses DEFAULT_SKIP_PATTERN; pass "" explicitly to
    disable skip-detection entirely rather than falling back to the default."""
    if skip_pattern is None:
        skip_pattern = DEFAULT_SKIP_PATTERN
    primary_dir, secondary_dir = root / primary, root / secondary
    primary_files = sorted(primary_dir.glob(f"*{file_suffix}")) if primary_dir.exists() else []
    secondary_files = sorted(secondary_dir.glob(f"*{file_suffix}")) if secondary_dir.exists() else []

    num_to_primary = {}
    for f in primary_files:
        m = re.match(r"(\d+)-", f.name)
        if m:
            num_to_primary[m.group(1)] = f"{primary}/{f.name}"

    link_re = re.compile((link_pattern or DEFAULT_LINK_PATTERN).format(primary=primary, secondary=secondary))
    skip_re = re.compile(skip_pattern) if skip_pattern else None

    covered = {}
    for sf in secondary_files:
        text = sf.read_text(errors="replace")
        for m in link_re.finditer(text):
            ref, num = m.group(1), m.group(2)
            # ref is either a full "primary/NN-slug.md" filename, or a bare
            # "primary/NN" / "secondary/NN" folder+number with no filename at
            # all (this repo's own threads/21-30 cite sources exactly that
            # way). Only a full filename is used as-is; the bare form always
            # resolves through num_to_primary regardless of which folder it
            # named, since a bare number carries no filename of its own.
            is_full_filename = ref.startswith(f"{primary}/") and ref != f"{primary}/{num}"
            target = ref if is_full_filename else num_to_primary.get(num, ref)
            covered.setdefault(target, []).append(f"{secondary}/{sf.name} (via {ref})")

    # slug-matching fallback
    slug_to_secondary = {}
    for sf in secondary_files:
        slug_to_secondary.setdefault(_slug(sf), []).append(f"{secondary}/{sf.name}")
    for pf in primary_files:
        rel = f"{primary}/{pf.name}"
        if rel in covered:
            continue
        slug = _slug(pf)
        if slug in slug_to_secondary:
            covered[rel] = [s + " (via matching filename slug)" for s in slug_to_secondary[slug]]

    uncovered, skipped = [], []
    for pf in primary_files:
        rel = f"{primary}/{pf.name}"
        if rel in covered:
            continue
        if skip_re and skip_re.search(pf.read_text(errors="replace")):
            skipped.append((rel, "matched skip_pattern"))
        else:
            uncovered.append(rel)

    return CoverageResult(covered=covered, uncovered=uncovered, skipped=skipped)
