# Documentation Style Guide

- **Status**: Active
- **Last Updated**: 2026-03-27
- **Reference map**: [Reference Guides Index](README.md)
- **Back**: [Guides - Reference](README.md)

## Goals

- Make formatting consistent and reviewable.
- Keep diffs small and deterministic.
- Ensure docs render correctly in GitHub and Sphinx.
- Provide a minimal toolchain that is low-friction to run locally and in CI.

______________________________________________________________________

## Structure and Layout

### Metadata Block (SSOT)

- Every SSOT doc starts with a title, then the metadata list.
- Use a thematic break after metadata to separate it from content.
- Keep metadata fields consistent: Status, Last Updated, Reference map, Back.
- Reference map points to the domain map (index) for the document.
- Split section files link to their parent document.
- If the document is the domain map, use "This document".
- Data-platform domain map: [`docs/guides/data-platform/README.md#data-platform---overview`](../data-platform/README.md#data-platform---overview).
- ADR domain map: [`docs/adr/adr-index.md`](../../adr/adr-index.md).
- Use a single-line Reference map entry (avoid wrapped link lines).

### Headings

- Use a single H1 per document.
- Do not skip heading levels (H2 -> H3 is allowed; H2 -> H4 is not).
- Add a blank line before and after headings.

### File Naming

- Governed docs root is [`docs/README.md`](../../README.md); naming policy is loaded from
  [`.config/tooling/repo/doc_naming.toml`](../../../.config/tooling/repo/doc_naming.toml).
- Default rule for docs is lowercase kebab-case: `lowercase-kebab-case.md`.
- Ordered filenames use `NN-lowercase-kebab.md` and are allowed only in policy-listed series
  directories.
- ADR filenames use `adr-NNN-lowercase-kebab.md`.
- Live convention filenames under [`docs/README.md`](../../README.md) are limited to the structured
  `docs_convention_files`
  entries in [`.config/tooling/repo/doc_naming.toml`](../../../.config/tooling/repo/doc_naming.toml).
- Repo-wide uppercase Markdown convention files are limited to the structured
  `repo_convention_files` and `root_allow_files` entries in the same policy.
- Any new exception must be added to the tracked policy first with `owner`, `reason`, and
  `expires_on`; do not introduce ad hoc casing waivers in individual checks.

### Paragraphs and Line Breaks

- Keep paragraphs short; avoid multi-screen paragraphs.
- Use one blank line between paragraphs.
- Do not use trailing spaces for line breaks unless intentional.
- Do not rely on soft line wraps for visible line breaks; use list items or separate paragraphs when
  you need distinct lines (especially in headers and footers).
- Keep header/footer reference list items under the wrap limit (100 chars); shorten link text when
  needed to avoid mdformat reflow.
- End every file with a single newline; no trailing blank lines (enforced by pre-commit
  end-of-file-fixer + mdformat).

### Lists

- Indent list items with 2 or 4 spaces; never odd indentation.
- Use a blank line before a list when it follows a paragraph.
- Keep simple sibling list items tight: do not insert blank lines between items when each item is a
  single paragraph, even if one item wraps onto continuation lines.
- Reserve loose lists (blank lines between items) for items that intentionally contain multiple
  block elements, such as nested lists, fenced code blocks, or multiple paragraphs.
- Use `1.` for ordered list markers; let Markdown auto-number.
- Keep list items consistent in grammar and tense.

### Code Blocks

- Use fenced code blocks with backticks; triple backticks by default, longer only for nesting.
- Language identifiers are lowercase, single-token, and selected from the approved list below.
- Use backticks only; tildes (\~~~) are not allowed.
- Closing fence lines contain only backticks (no trailing text).
- Do not indent fenced code blocks unless they appear inside list items.
- For list items, indent the fence to align with the list item text column.
- Keep code examples minimal, runnable, and focused on the point being made.

Approved language identifiers:

- `bash`, `diff`, `groovy`, `ini`, `json`, `markdown`, `mermaid`, `powershell`, `promql`,
  `pycon`, `python`, `sql`, `text`, `toml`, `yaml`.
- To add a new identifier, update this list plus
  [`scripts/checks/check_doc_format.py`](../../../scripts/checks/check_doc_format.py) and [`scripts/checks/check_markdown_format.py`](../../../scripts/checks/check_markdown_format.py).

Command and output separation:

- Command blocks use `bash` or `powershell` and contain only commands plus optional comments.
- Use `bash` for POSIX shells; do not use `sh` or `shell`.
- Do not include shell prompts (`$`, `PS>`); keep blocks copy/paste friendly.
- Output belongs in a separate `text` block, introduced by a short label like "Output:" or
  "Example output:".

Doctest and REPL:

- Use `pycon` for doctest/REPL prompts (`>>>`, `...`).
- Use `python` for snippets without prompts.
- Keep REPL transcripts short; avoid mixing REPL prompts inside shell blocks.

Data and config snippets:

- Use `json`, `yaml`, `toml`, or `ini` for configuration examples.
- Snippets should be valid for the declared language.
- Public examples must import symbols from canonical concrete modules; do not rely on package-root
  or subpackage forwarding that the library does not expose.

Fences inside fences:

- If you need to show a fence in a code block, use a longer outer fence (four backticks) so the
  inner fence renders correctly.
- Format checks enforce language identifiers, prompt-free command blocks, and no leading or
  trailing blank lines inside fences.

#### Code Block Examples

Command:

```bash
python -m scripts.checks.check_doc_format
```

Output:

```text
[OK] All format checks passed!
```

Python snippet:

```python
from di_effect_core.result.base import Result

result = Result.success(1)
```

REPL (pycon):

```pycon
>>> from di_effect_core.result.base import Result
>>> Result.success(1)
Result.success(1)
```

Config:

```toml
[tool.example]
enabled = true
timeout_s = 30
```

Nested fence:

````markdown
```python
print("ok")
```
````

### Tables

- Include a header row and separator row.
- Columns 2-9; prefer 2-5. Split tables that exceed seven columns or 120 characters unless a
  matrix-style reference table needs 8-9 columns.
- Keep column counts consistent across rows.
- Use noun-style headers and include units in headers when relevant.
- Keep column types consistent (text vs numeric vs status).
- Align numeric columns to the right (`---:`), text to the left (`---`), status to center (`:---:`).
- Use `Yes`/`No` and `N/A` consistently; avoid empty cells except intentional section dividers.
- Keep cells short (phrases, not sentences); move explanations to Notes or below the table.
- Escape literal `|` as `\|` inside table cells.

### Thematic Breaks

- Use canonical thematic breaks (`---`).
- Do not mix markers; rely on normalization tooling.
- Use the repo formatter wrapper (`python -m scripts.run.run_markdown_format`), not raw
  `python -m mdformat`, so thematic breaks stay canonical.

### Auto-Generated Blocks

- Use `<!-- DOC-AUTO: block_id -->` and `<!-- /DOC-AUTO -->` for generated metrics.
- Do not edit inside auto blocks; run `python -m scripts.maintenance.update_doc_auto_blocks`
  ([update_doc_auto_blocks.py](../../../scripts/maintenance/update_doc_auto_blocks.py)).
- Auto blocks are checked via `python -m scripts.checks.check_doc_freshness`
  ([check_doc_freshness.py](../../../scripts/checks/check_doc_freshness.py)).
- Tracked generated Markdown must stay commit-stable: do not store render-time wall-clock stamps or
  checkout-specific Git state in committed docs; keep volatile provenance in runtime/state artifacts
  instead.

### Templates and Placeholders

- Templates live under
  [adr-template.md](../../adr/templates/adr-template.md) (other template dirs require SSOT approval).

- Placeholder tokens are allowed only in template directories or fenced code blocks.

- Allowed placeholder tokens:

  ```text
  TODO
  TBD
  XXX
  FIXME
  ```

- Placeholder scans use `python -m scripts.maintenance.scan_placeholders`
  ([scan_placeholders.py](../../../scripts/maintenance/scan_placeholders.py)).

______________________________________________________________________

## Linking Rules

- Prefer relative links within the repo.
- In docs under [`docs/`](../../README.md), link to `docs/...` or local files to keep Sphinx
  happy.
- In navigation or entry documents, render concrete repo files as Markdown links instead of bare
  code-formatted paths.
- For tracked repo entrypoints with human-navigation value, link stable non-Markdown files too
  (for example `.toml`, `.yaml`, `.yml`, `.py`, `.json`, `.ini`, `.txt`, `justfile`,
  `Dockerfile`).
- Never embed host-specific absolute filesystem paths such as Windows user-home or POSIX home-
  directory paths in tracked docs; use repo-relative links or neutral placeholders instead.
- Avoid linking to directories; link to a specific file (e.g., `EXAMPLES.md`).
- External links should be stable, official sources.

______________________________________________________________________

## Sphinx Compatibility

- Keep Sphinx/MyST directives out of `.md` (no toctree/include directive blocks).
- If you need Sphinx-only features, place them in `.rst` files.

______________________________________________________________________

## Tooling Baseline (Repo Standard)

These are already wired into the repo and are the default path:

- Format: `python -m scripts.run.run_markdown_format` (mdformat).
- Format lint (SSOT): `python -m scripts.checks.check_doc_format`.
- Markdown lint: `python -m scripts.checks.check_markdown_lint` (markdownlint-cli2,
  config [`.config/lint/markdown/.markdownlint-cli2.yaml`](../../../.config/lint/markdown/.markdownlint-cli2.yaml)).
- Structure lint: `python -m scripts.checks.check_markdown_structure` (thematic breaks + table
  structure).
- Mermaid render: `python -m scripts.checks.check_mermaid_render --root docs` (config
  [`.config/lint/markdown/mermaid.json`](../../../.config/lint/markdown/mermaid.json)).
- Link check: `python -m scripts.lint.check_doc_links`.
- Doc path guidance: `python -m scripts.checks.check_doc_path_guidance`.
- External link check: `lychee` (config [`.config/tooling/docs/lychee.toml`](../../../.config/tooling/docs/lychee.toml), required for full doc
  checks).
- Spelling: `codespell` (config [`.config/lint/prose/codespell.ini`](../../../.config/lint/prose/codespell.ini)).
- Prose lint: `python -m scripts.run.run_vale --include-ssot` (config
  [`.config/lint/prose/vale.ini`](../../../.config/lint/prose/vale.ini)).
- Size check: `python -m scripts.checks.check_doc_size`.
- EOF cleanup: `pre-commit run end-of-file-fixer --all-files` (preferred).
- Line endings: `pre-commit run mixed-line-ending --all-files` (preferred).
- Thematic breaks: `mdformat` (no custom fixer required).
- Docs index: `python -m scripts.maintenance.generate_docs_toctree`.
- Full gate: `python -m scripts.run.run_doc_checks`.
- Governance policy: [`.config/tooling/docs/governance.toml`](../../../.config/tooling/docs/governance.toml).
- Freshness gate: `python -m scripts.checks.check_doc_freshness`.
- Auto blocks: `python -m scripts.maintenance.update_doc_auto_blocks`.
- Table and markdown normalization (SSOT): `python -m scripts.run.run_markdown_format --include-ssot`.

Notes:

- mdformat includes [`docs/`](../../README.md) by default; use `--exclude-ssot` to skip canonical docs.
- Pre-commit hooks are configured in [`.pre-commit-config.yaml`](../../../.pre-commit-config.yaml).
- markdownlint-cli2 requires config filenames to end with `.markdownlint-cli2.*`; we use
  [`.config/lint/markdown/.markdownlint-cli2.yaml`](../../../.config/lint/markdown/.markdownlint-cli2.yaml) as the canonical dotfile name (stable; do not
  rename or relocate).
- Mermaid render supports cache + parallel jobs: `--jobs`, `--cache/--no-cache`.
- Set `DI_EFFECT_MERMAID_JOBS=16` locally to maximize throughput; set `DI_EFFECT_MERMAID_CACHE=0` to
  force full re-renders. Use `DI_EFFECT_MERMAID_JOBS_MIN` and `DI_EFFECT_MERMAID_JOBS_MAX` to tune
  auto-scaling defaults when `--jobs`/`DI_EFFECT_MERMAID_JOBS` are not set.
- `run_doc_checks`/`run_policy` accept `--mermaid-jobs` and `--mermaid-cache/--no-mermaid-cache`
  passthroughs.
- Override Mermaid CLI config with `--mermaid-config` for non-default themes or settings.
- Mermaid render requires mermaid-cli (`mmdc`) or an `npx`-resolvable install.
- `run_doc_checks` runs codespell + vale when available; lychee is required and fails doc checks
  when missing.

______________________________________________________________________

## Recommended Modern Tools (Optional)

- `cspell`: spelling checks across docs and code (alternative to codespell).
- `textlint`: optional prose linting for multilingual docs (use only if Vale rules are
  insufficient).

Use these if you want stricter editorial enforcement beyond the repo baseline.

______________________________________________________________________

## Best Practice Workflow

1. Draft content with the structure rules above.
1. Run `pre-commit run end-of-file-fixer --all-files`.
1. Run `python -m scripts.run.run_markdown_format`.
1. Run `python -m scripts.maintenance.generate_docs_toctree`.
1. Run `python -m scripts.run.run_doc_checks`.
1. Fix any SSOT-specific warnings from `check_doc_format`.
1. Keep links relative and avoid directory links.
