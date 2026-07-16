"""Shared file-walking helpers."""

from pathlib import Path

DEFAULT_EXCLUDE_DIRS = {
    ".git", "__pycache__", "node_modules", ".venv", "venv", "dist", "build",
    ".mypy_cache", ".pytest_cache", ".tox",
}
DEFAULT_EXCLUDE_PREFIXES = (".venv",)


def walk_repo_files(root: Path, suffixes=None, exclude_dirs=None, exclude_prefixes=None):
    """Yields every file under root, skipping common noise directories.

    exclude_dirs/exclude_prefixes extend (not replace) the defaults, so callers
    don't need to re-list .git/__pycache__/etc every time.
    """
    exclude = DEFAULT_EXCLUDE_DIRS | (exclude_dirs or set())
    prefixes = DEFAULT_EXCLUDE_PREFIXES + tuple(exclude_prefixes or ())
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        rel_parts = p.relative_to(root).parts
        if any(part in exclude or part.startswith(prefixes) for part in rel_parts):
            continue
        if suffixes and p.suffix not in suffixes:
            continue
        yield p


def top_level_dirs(root: Path, exclude_dirs=None, exclude_prefixes=None):
    """Real top-level directory names in root, minus the noise dirs — the set
    citations.py treats as valid path-reference prefixes when nothing is
    configured explicitly."""
    exclude = DEFAULT_EXCLUDE_DIRS | (exclude_dirs or set())
    prefixes = DEFAULT_EXCLUDE_PREFIXES + tuple(exclude_prefixes or ())
    out = set()
    for p in root.iterdir():
        if p.is_dir() and p.name not in exclude and not p.name.startswith(prefixes):
            out.add(p.name)
    return out
