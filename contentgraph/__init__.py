"""contentgraph: relationship checks for a content corpus a code graph can't see.

Three checks, each repo-agnostic by default:
  citations   every path-like reference in your docs resolves to a real file
  coverage    every item in a "primary" folder has at least one companion in
              a "secondary" folder (a content piece with no thread written for
              it, a spec with no test, a changelog entry with no release note)
  term-scan   a term appears (or doesn't) anywhere in the repo, with an
              allowlist for lines that should legitimately keep it
"""

__version__ = "0.1.0"
