#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

from .citations import check_citations
from .coverage import check_coverage
from .termscan import term_scan


def cmd_citations(args):
    root = Path(args.root).resolve()
    checked, problems = check_citations(root, args.sources, extra_prefixes=args.extra_prefix,
                                        file_suffix=args.file_suffix)
    print(f"Checked {checked} path references across {', '.join(args.sources)}.")
    if not problems:
        print("All citations resolve to real files. Clean.")
        return 0
    print(f"\n{len(problems)} broken reference(s):\n")
    for p in problems:
        print(f"  {p.source_file}\n    -> {p.reference}  ({p.reason})")
    return 1


def cmd_coverage(args):
    root = Path(args.root).resolve()
    result = check_coverage(root, args.primary, args.secondary,
                             link_pattern=args.link_pattern, skip_pattern=args.skip_pattern,
                             file_suffix=args.file_suffix)
    total_primary = len(result.covered) + len(result.uncovered) + len(result.skipped)
    print(f"{total_primary} {args.primary} files, {len(result.covered)} with at least one {args.secondary} companion.\n")
    if result.skipped:
        print(f"{len(result.skipped)} skipped (matched --skip-pattern, not counted as gaps):")
        for rel, reason in result.skipped:
            print(f"  {rel}")
        print()
    if result.uncovered:
        print(f"{len(result.uncovered)} file(s) with no {args.secondary} companion:")
        for u in result.uncovered:
            print(f"  {u}")
        return 1
    print(f"Every {args.primary} file has a {args.secondary} companion. Clean.")
    return 0


def cmd_termscan(args):
    root = Path(args.root).resolve()
    suffixes = set(args.suffix) if args.suffix else None
    hits = term_scan(root, args.term, allow_patterns=args.allow, suffixes=suffixes)
    print(f"Scanned for '{args.term}' (case-insensitive), {len(args.allow)} allowlist pattern(s) applied.\n")
    if not hits:
        print("No un-allowlisted matches. Clean.")
        return 0
    print(f"{len(hits)} match(es):\n")
    for h in hits:
        print(f"  {h.file}:{h.line}: {h.snippet}")
    return 1


def main():
    ap = argparse.ArgumentParser(prog="contentgraph", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("citations", help="verify every path-like reference in your docs resolves to a real file")
    c.add_argument("sources", nargs="+", help="folders (relative to --root) to scan for citations, e.g. docs changelog")
    c.add_argument("--root", default=".", help="repo root (default: current directory)")
    c.add_argument("--extra-prefix", action="append", default=[],
                    help="recognize a path prefix beyond the auto-detected top-level dirs, e.g. pkg/results (repeatable)")
    c.add_argument("--file-suffix", default=".md", help="suffix of the source files to scan (default: .md)")
    c.set_defaults(func=cmd_citations)

    v = sub.add_parser("coverage", help="check every file in one folder has a companion in another")
    v.add_argument("primary", help="folder whose files must each have a companion")
    v.add_argument("secondary", help="folder to look for companions in")
    v.add_argument("--root", default=".")
    v.add_argument("--link-pattern", default=None,
                    help="regex with {primary}/{secondary} placeholders identifying an explicit cross-reference "
                         "(default matches 'pulled from <folder>/<number>')")
    v.add_argument("--skip-pattern", default=None,
                    help="regex; a primary file matching this is excluded from the gap report "
                         "(default matches '**Status:** SUPERSEDED')")
    v.add_argument("--file-suffix", default=".md", help="suffix of the files to pair up (default: .md)")
    v.set_defaults(func=cmd_coverage)

    t = sub.add_parser("term-scan", help="repo-wide search for a term, with an allowlist")
    t.add_argument("term")
    t.add_argument("--root", default=".")
    t.add_argument("--allow", action="append", default=[], help="regex; matching lines are suppressed (repeatable)")
    t.add_argument("--suffix", action="append", default=None, help="restrict to these file suffixes (repeatable)")
    t.set_defaults(func=cmd_termscan)

    args = ap.parse_args()
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
