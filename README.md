# contentgraph

Three checks for relationships between files that a code-structure graph
can't see: broken citations, missing companions, and repo-wide terminology
drift. Built for documentation, content pipelines, spec/test pairs — anywhere
a project has files that reference each other in prose instead of in code.

## Why this exists

A code intelligence graph (call graphs, imports, Tree-sitter) is great at
"what calls what." It has nothing to say about a Markdown file citing a
result file that got renamed, a content piece with no companion write-up, or
a factual correction applied to the ten files you remembered instead of the
ninety that actually needed it. Those are the failure modes that actually
happen in a docs/content corpus, and none of them show up in a function call
graph.

This tool was extracted from a real content pipeline after exactly that last
failure — a terminology fix ("laptop" → "desktop workstation") applied to a
dozen recently-touched files, missing roughly ninety others scattered across
the rest of the repo. `term-scan` is the fix for that specific mistake;
`citations` and `coverage` came from auditing the same repo for adjacent
problems.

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
every real top-level directory in your repo as a valid citation prefix.
Handles glob references (`results/*.json` — passes if at least one file
matches) and shell-style brace lists (`results/{a,b,c}.json` — each branch
must resolve, since each one names a specific file).

```bash
contentgraph citations content threads notes --root .
```

```
Checked 253 path references across content, threads, notes.
All citations resolve to real files. Clean.
```

Or, with a broken one:

```
2 broken reference(s):

  content/12-example.md
    -> results/renamed-file.json  (file does not exist)
  threads/08-example.md
    -> results/*-old-prefix.json  (no file matches glob)
```

Use `--extra-prefix` for a nested location that isn't itself a top-level
directory (e.g. `pkg/results`).

### `coverage` — every file in one folder has a companion in another

Checks that every file in a "primary" folder (a content piece, a spec, a
changelog entry) has at least one companion in a "secondary" folder (a
thread, a test, a release note). Three ways a companion gets recognized:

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
contentgraph coverage content threads --root .
```

```
53 content files, 50 with at least one threads companion.

3 skipped (matched --skip-pattern, not counted as gaps):
  content/27-cold-vs-warm-start.md
  content/28-prompt-length-vs-speed.md
  content/32-ttft-five-models.md

Every content file has a threads companion. Clean.
```

### `term-scan` — repo-wide search, with an allowlist for what should stay

```bash
contentgraph term-scan laptop --root . --allow "laptop-5060ti" --allow "laptop-sm-a356e"
```

```
Scanned for 'laptop' (case-insensitive), 2 allowlist pattern(s) applied.

3 match(es):

  CLAUDE.md:88: python benchmarks/run_bench.py --device laptop-5060 Ti --model <path>
  ...
```

Scans the whole tree by default — every check in this tool does — because
"the files I remember touching" is exactly the scope that produces false
confidence. `--suffix` restricts to specific file types if you don't want to
scan everything (`.py`, `.svg`, `.json`, etc. are included by default
alongside `.md`).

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
