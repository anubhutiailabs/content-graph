# contentgraph

![contentgraph — relationship checks for a content corpus a code graph can't see](assets/social-card.png)

Three checks for relationships between files that a code-structure graph
can't see: broken citations, missing companions, and repo-wide terminology
drift. Works on any repo that has files referencing each other in prose
instead of in code — documentation, blog/content pipelines, spec-and-test
pairs, wikis, changelogs, RFC directories.

## Why this exists

A code intelligence graph (call graphs, imports, Tree-sitter) is great at
"what calls what." It has nothing to say about a doc citing a data file that
got renamed, a spec with no test written against it, a blog post with no
follow-up thread, or a terminology fix applied to the ten files someone
remembered instead of the ninety others scattered across the rest of the
repo. Those are the failure modes that actually happen in a docs/content
corpus, and none of them show up in a function call graph — they need their
own tool, which is what this is.

Three commands, each usable on its own:

- **`citations`** — every path-like reference in your docs resolves to a real file
- **`coverage`** — every file in one folder has a companion in another (a post with no thread, a spec with no test, a changelog entry with no release note)
- **`term-scan`** — a term appears (or doesn't) anywhere in the repo, with an allowlist for lines that should legitimately keep it

## Why this keeps an AI coding agent's context small

An agent checking "does every citation in this repo still resolve" has two
ways to do it: read every referenced file to check it exists (or grep the
tree and reason over the matches), or run one command and read a compact
report. The first costs tokens proportional to the corpus size — every file
an agent opens goes into its context window and stays there for the rest of
the conversation. The second doesn't, because the actual tree-walking,
path-matching, and filename-comparing runs in a subprocess at zero token
cost — only the result (a handful of lines, or "Clean.") ever reaches the
model.

Measured against a real repo (numbers are real byte counts from an actual
run; token figures are a standard ~4-chars-per-token estimate, not an exact
count for any specific tokenizer):

- **Citations and coverage** were checked across 3 documentation folders
  containing 135 markdown files (280,762 bytes total).
- **The terminology scan** covers the whole repo by default — every file
  matching a text/data extension the tool actually scans (`.md`, `.py`,
  `.json`, `.svg`, `.txt`, `.html`, `.js`, `.ts`, `.yaml`), not just docs.
  In this repo that's 2,134 files (407 markdown, 930 JSON, 121 Python, 614
  SVG, and others) totaling roughly 19.9 MB.

| Task | Reading the files directly | `contentgraph` output |
|---|---|---|
| Verify 253 citations across 135 markdown files | 280,762 bytes (~70k tokens) | 113 bytes (~28 tokens) |
| Check every post has a companion thread (same 135 files) | 280,762 bytes (~70k tokens) | 275 bytes (~70 tokens) |
| Repo-wide terminology scan (2,134 files of 9 types, one real run, 19 matches found) | 19,892,279 bytes (~5.0M tokens) | 2,810 bytes (~700 tokens) — output scales with matches found, not files scanned |

This is the same reason a code-structure graph is worth using instead of
grepping a codebase from scratch every time — the same principle just didn't
have a tool for the content/docs side of a repo until now.

## Install

```bash
pip install git+https://github.com/AnubhutiAILabs/content-graph.git
```

Or clone and install locally:

```bash
git clone https://github.com/AnubhutiAILabs/content-graph.git
cd content-graph
pip install -e .
```

No dependencies beyond the standard library.

## Usage

### `citations` — every path-like reference resolves to a real file

Zero-config: instead of a hardcoded list of "known" folder names, it treats
every real top-level directory in your repo as a valid citation prefix, so it
adapts to whatever structure your repo already has. Handles glob references
(`data/*.csv` — passes if at least one file matches) and shell-style brace
lists (`data/{a,b,c}.json` — every branch must resolve, since each one names
a specific file rather than a wildcard).

```bash
contentgraph citations docs --root .
```

```
Checked 3 path references across docs.
All citations resolve to real files. Clean.
```

Or, with a broken one:

```
1 broken reference(s):

  docs/13-roadmap.md
    -> data/roadmap-draft.json  (file does not exist)
```

Use `--extra-prefix` for a nested location that isn't itself a top-level
directory (e.g. `pkg/results`).

### `coverage` — every file in one folder has a companion in another

Checks that every file in a "primary" folder (a post, a spec, a changelog
entry) has at least one companion in a "secondary" folder (a thread, a test,
a release note). Three ways a companion gets recognized:

1. The secondary file's text matches an explicit cross-reference (default
   pattern: `pulled from <folder>/<number>`, in either full-filename or bare
   `folder/NN` form — override with `--link-pattern` for your own convention)
2. An identical filename slug (leading `NN-` stripped) between the two files
   — catches companions that independently cite a shared external source
   rather than citing each other directly
3. Anything neither of the above catches is reported as a real gap

A primary file whose own text matches `--skip-pattern` (default: a
`**Status:** SUPERSEDED` marker) is excluded from the gap report entirely,
rather than producing a false positive for content that was deliberately
retired or merged elsewhere.

```bash
contentgraph coverage docs posts --root .
```

```
2 docs files, 1 with at least one posts companion.

1 file(s) with no posts companion:
  docs/13-roadmap.md
```

### `term-scan` — repo-wide search, with an allowlist for what should stay

```bash
contentgraph term-scan "legacy pipeline" --root . --allow "legacy-pipeline"
```

```
Scanned for 'legacy pipeline' (case-insensitive), 1 allowlist pattern(s) applied.

1 match(es):

  docs/14-old-naming.md:2: entry still says legacy pipeline in plain prose here.
```

Scans the whole tree by default — every command in this tool does — because
"the files I remember touching" is exactly the scope that produces false
confidence after a rename or a correction. `--suffix` restricts to specific
file types if you don't want to scan everything (`.py`, `.svg`, `.json`, etc.
are included by default alongside `.md`).

## Design notes

- **Zero-config where the signal is generalizable.** Citations auto-detects
  path prefixes from real directories instead of needing a project-specific
  config file. Coverage's slug-matching needs no configuration either — only
  the explicit-citation pattern is project-specific enough to warrant a flag.
- **Scans the whole repo, not a passed-in scope.** Every command walks the
  full tree (minus `.git`, `__pycache__`, `.venv`, etc.) by default. A tool
  that only checks what you point it at reproduces the exact failure mode it
  exists to catch.
- **No dependencies.** Standard library only — `re`, `pathlib`, `argparse`,
  `glob`. This is meant to be trivial to vendor or run in CI without adding
  to a project's dependency surface.

## Development

```bash
pip install -e ".[test]"
pytest
```

## License

MIT — see [LICENSE](LICENSE).
