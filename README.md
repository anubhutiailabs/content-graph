# contentgraph

![contentgraph — relationship checks for a content corpus a code graph can't see](assets/social-card.png)

Three checks for relationships between files that a code-structure graph
can't see: broken citations, missing companions, and repo-wide terminology
drift. Works on any repo where files reference each other in prose instead
of in code — documentation, blog/content pipelines, spec-and-test pairs,
wikis, changelogs, RFC directories.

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

## A worked example

Every output block below is a real run against this tree — a docs corpus
that just went through an ordinary quarter of maintenance:

```
your-repo/
├── docs/
│   ├── 01-getting-started.md      cites data/regions.json
│   ├── 02-benchmarks.md           cites data/latency-{eu,us}.csv, data/throughput-2024.json, data/*.json
│   ├── 03-architecture.md         **Status:** SUPERSEDED — merged into 01
│   └── guides/
│       └── 04-deployment.md       new this quarter
├── data/
│   ├── regions.json
│   ├── latency-eu.csv
│   ├── latency-us.csv
│   └── throughput.json            ← renamed from throughput-2024.json
└── posts/
    ├── 01-getting-started.md      companion post for docs/01
    └── 05-benchmark-week.md       says "pulled from docs/02"
```

Three things changed recently, each a classic silent breakage:
`data/throughput-2024.json` was renamed to `throughput.json`, the product
was renamed from *FlowPipe* to *StreamKit*, and a deployment guide was
added without a companion post. One check catches each.

### `citations` — every path-like reference resolves to a real file

Zero-config: instead of a hardcoded list of "known" folder names, it treats
every real top-level directory in your repo as a valid citation prefix, so
it adapts to whatever structure your repo already has. Source folders are
scanned recursively — `docs/guides/04-deployment.md` is checked the same as
a file at the top of `docs/`. Glob references (`data/*.csv`) pass if at
least one file matches; shell-style brace lists (`data/latency-{eu,us}.csv`)
expand and require every branch to resolve, since each branch names a
specific file rather than a wildcard.

```bash
contentgraph citations docs --root .
```

```
Checked 6 path references across docs.

1 broken reference(s):

  docs/02-benchmarks.md
    -> data/throughput-2024.json  (file does not exist)
```

The rename is caught — including here, where the reference sits at the end
of a sentence in ordinary prose:

> Raw latency numbers are in data/latency-{eu,us}.csv and the aggregated
> summary lives in data/throughput-2024.json. All region metadata: data/*.json.

After fixing the doc:

```
Checked 6 path references across docs.
All citations resolve to real files. Clean.
```

Flags: `--extra-prefix` recognizes a nested location that isn't itself a
top-level directory (e.g. `pkg/results`, repeatable); `--file-suffix` scans
source files other than the default `.md`.

### `coverage` — every file in one folder has a companion in another

Checks that every file in a "primary" folder (a post, a spec, a changelog
entry) has at least one companion in a "secondary" folder (a thread, a
test, a release note). Both folders are scanned recursively. A companion
gets recognized two ways:

1. The secondary file's text matches an explicit cross-reference — the
   default pattern matches `pulled from <folder>/<number>`, which is how
   `posts/05-benchmark-week.md` claims `docs/02-benchmarks.md` below
2. An identical filename slug (leading `NN-` stripped) between the two
   files — which is how `posts/01-getting-started.md` pairs with
   `docs/01-getting-started.md` without either file citing the other

Anything neither route catches is reported as a real gap. A primary file
whose own text matches `--skip-pattern` (default: a `**Status:** SUPERSEDED`
marker) is excluded from the gap report entirely, rather than producing a
false positive for content that was deliberately retired or merged
elsewhere.

```bash
contentgraph coverage docs posts --root .
```

```
4 docs files, 2 with at least one posts companion.

1 skipped (matched --skip-pattern, not counted as gaps):
  docs/03-architecture.md

1 file(s) with no posts companion:
  docs/guides/04-deployment.md
```

All three outcomes in one run: two docs covered (one per recognition
route), the superseded doc skipped instead of reported, and the new
deployment guide flagged as the genuine gap it is.

Flags: `--link-pattern` overrides the cross-reference convention — a
regular regex with `{primary}`/`{secondary}` placeholders for the folder
names, where group 1 captures the reference and group 2 the number
(quantifiers like `\d{2}` are fine); `--skip-pattern` overrides the
superseded marker; `--file-suffix` pairs files other than the default
`.md`.

### `term-scan` — repo-wide search, with an allowlist for what should stay

The product was renamed from *FlowPipe* to *StreamKit*, and every file
someone remembered touching was fixed. But `docs/guides/04-deployment.md`
legitimately still says `pip install flowpipe-legacy` — that's the real
package name — so a plain grep drowns the signal in noise you've already
judged acceptable. The allowlist encodes that judgment:

```bash
contentgraph term-scan FlowPipe --root . --allow flowpipe-legacy
```

```
Scanned for 'FlowPipe' (case-insensitive), 1 allowlist pattern(s) applied.

1 match(es):

  posts/05-benchmark-week.md:5: We re-ran everything on the FlowPipe cluster before the rename.
```

Scans the whole tree by default — every command in this tool does — because
"the files I remember touching" is exactly the scope that produces false
confidence after a rename or a correction. Every occurrence is reported, so
a line mentioning the term twice counts as two matches.

Flags: `--allow` suppresses lines matching a regex (repeatable); `--suffix`
restricts to specific file types (repeatable) if you don't want the default
set (`.md`, `.py`, `.json`, `.svg`, `.txt`, `.html`, `.js`, `.ts`, `.yaml`,
`.yml`).

## Exit codes

Every command exits `0` when clean and `1` when it found something, so each
one drops into CI or a pre-commit hook as-is:

```bash
contentgraph citations docs --root . && contentgraph coverage docs posts --root .
```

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

## Design notes

- **Zero-config where the signal is generalizable.** Citations auto-detects
  path prefixes from real directories instead of needing a project-specific
  config file. Coverage's slug-matching needs no configuration either — only
  the explicit-citation pattern is project-specific enough to warrant a flag.
- **Scans the whole repo, not a passed-in scope.** Every command walks the
  full tree (minus `.git`, `__pycache__`, `.venv`, etc.) by default, and
  source folders are walked recursively. A tool that only checks what you
  point it at reproduces the exact failure mode it exists to catch.
- **False negatives are treated as bugs.** A checker that silently skips a
  reference is worse than no checker, because it converts "unknown" into
  "verified". Sentence-ending citations (`data/foo.json.`), brace lists
  containing version-like dots (`Qwen2.5`), and nested folders all have
  regression tests because each once slipped through.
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
