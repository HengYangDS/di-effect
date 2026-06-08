# Documentation Style Guide

- **Status**: Active
- **Last Updated**: 2026-05-28
- **Reference map**: [Reference Guides Index](README.md)
- **Back**: [Guides - Reference](README.md)

## Goals

- Make formatting consistent and reviewable.
- Keep diffs small and deterministic.
- Ensure docs render correctly in GitHub and Sphinx.
- Provide a minimal toolchain that is low-friction to run locally and in CI.

---

## Structure and Layout

### Metadata Block (SSOT)

- Every SSOT doc starts with a title, then the metadata list.
- Use a thematic break after metadata to separate it from content.
- Keep metadata fields consistent: Status, Last Updated, Reference map, Back.
- Reference map points to the domain map (index) for the document.
- Split section files link to their parent document.
- If the document is the domain map, use "This document".
- Data-platform domain map:
  [`docs/guides/data-platform/README.md#data-platform---overview`][guide-readme].
- ADR domain map: [`docs/decisions/adr/adr-index.md`](../../decisions/adr/adr-index.md).
- Use a single-line Reference map entry (avoid wrapped link lines).

### Headings

- Use a single H1 per document.
- Do not skip heading levels (H2 -> H3 is allowed; H2 -> H4 is not).
- Add a blank line before and after headings.

### File Naming

- Governed docs root is [`docs/README.md`](../../README.md); naming policy is loaded from
  [`.config/tooling/repo/doc_naming.toml`][policy-doc-naming].
- Default rule for docs is lowercase kebab-case: `lowercase-kebab-case.md`.
- Ordered filenames use `NN-lowercase-kebab.md` and are allowed only in policy-listed series
  directories.
- ADR filenames use `adr-NNN-lowercase-kebab.md`.
- Live convention filenames under [`docs/README.md`](../../README.md) are limited to the structured
  `docs_convention_files` entries in [`.config/tooling/repo/doc_naming.toml`][policy-doc-naming].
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
  the relevant scope requires it to avoid mdformat reflow.
- End every file with a single newline; no trailing blank lines (enforced by pre-commit
  end-of-file-fixer + mdformat).

### Lists

- Indent list items with 2 or 4 spaces; never odd indentation.
- Use a blank line before a list when it follows a paragraph.
- Keep simple sibling list items tight: do not insert blank lines between items when each item is a
  single paragraph, even if one item wraps onto continuation lines.
- Reserve loose lists (blank lines between items) for items that intentionally contain multiple
  block elements, such as nested lists, fenced code blocks, or multiple paragraphs.
- Use `1.` for every ordered list marker; do not manually increment sibling markers.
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

- `bash`, `diff`, `groovy`, `ini`, `json`, `markdown`, `mermaid`, `powershell`, `promql`, `pycon`,
  `python`, `sql`, `text`, `toml`, `yaml`.
- To add a new identifier, update this list plus
  `packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/content.py`
  ([implementation][implementation-content]) and
  `packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py`
  ([implementation][implementation-quality]).

Command and output separation:

- Command blocks use `bash` or `powershell` and contain only commands plus optional comments.
- Use `bash` for POSIX shells; do not use `sh` or `shell`.
- Do not include shell prompts (`$`, `PS>`); keep blocks copy/paste friendly.
- Output belongs in a separate `text` block, introduced by a short label like "Output:" or "Example
  output:".

Doctest and REPL:

- Use `pycon` for doctest/REPL prompts (`>>>`, `...`).
- Use `python` for snippets without prompts.
- Keep REPL transcripts short; avoid mixing REPL prompts inside shell blocks.

Data and config snippets:

- Use `json`, `yaml`, `toml`, or `ini` for configuration examples.
- Snippets should be valid for the declared language.
- Public examples must import symbols from canonical concrete modules; do not rely on package-root
  or subpackage forwarding that the library does not expose.
- Python and `pycon` examples follow the same import rule as source files: use
  `from module import symbol` for symbols and `import package.module as alias` for module
  namespaces; do not write `from package import module as alias`.

Fences inside fences:

- If you need to show a fence in a code block, use a longer outer fence (four backticks) so the
  inner fence renders correctly.
- Format checks enforce language identifiers, prompt-free command blocks, and no leading or trailing
  blank lines inside fences.

#### Code Block Examples

Command:

```bash
di-effect docs check content doc-format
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
- Columns 2-9; prefer 2-5. Split tables that exceed seven columns or 100 characters unless a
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
- Use the repo formatter wrapper (`di-effect docs format markdown`), not raw module-level `mdformat`
  invocation, so thematic breaks stay canonical.

### Auto-Generated Blocks

- Use `<!-- DOC-AUTO: block_id -->` and `<!-- /DOC-AUTO -->` for generated metrics.
- Do not edit inside auto blocks; run `di-effect docs auto-blocks`
  ([auto_blocks/main.py][implementation-main]).
- Auto blocks are checked via `di-effect docs check quality doc-freshness`
  ([check_doc_freshness.py][implementation-quality]).
- Tracked generated Markdown must stay commit-stable: do not store render-time wall-clock stamps or
  checkout-specific Git state in committed docs; keep volatile provenance in runtime/state artifacts
  instead.

### Templates and Placeholders

- Templates live under [adr-template.md](../../decisions/adr/templates/adr-template.md) (other
  template dirs require SSOT approval).
- Bare placeholder marker words are not allowed in tracked Markdown, including templates and fenced
  code blocks. Use concrete sample IDs, sample titles, or bracketed field descriptions that are safe
  to commit after review.
- Placeholder scans use `di-effect docs placeholders`
  ([scan_placeholders.py][implementation-placeholders]).

---

## Linking Rules

- Prefer relative links within the repo.
- In docs under [`docs/`](../../README.md), link to `docs/...` or local files to keep Sphinx happy.
- Link text is a semantic contract. It must name the concrete target or its role in the sentence,
  such as `authority`, `evidence`, `external`, `implementation`, `proof`, `registry`, `resource`,
  `runbook`, `schema`, or `workflow`.
- Do not use `source` or `reference` as bare visible link text. Those labels hide whether the target
  is code, proof, policy, evidence, a decision, or a named supporting document.
- The machine-owned generic-label and suggested-role inputs live in the
  [native Markdown policy][policy-doc-native-markdown]; update that policy before changing checker
  semantics.
- `di-effect docs check content reference-labels` scans live governed Markdown by default, including
  docs, examples, rules, skills, OpenSpec specs and active changes, and root entrypoints. Archived
  records are historical evidence and remain skipped unless the maintainer opts into archive review
  with `--include-archive`.
- For readable file targets, prefer the concrete target label, for example
  `` [`sync_metadata.py`][guide-readme] ``. Use a role label only when the visible file path would
  be too long or the sentence is about the target's role.
- Markdown normalizers that split long links use the same role vocabulary and fall back to the
  target leaf name, not to generic `source` or `reference` labels.
- In navigation or entry documents, render concrete repo files as Markdown links instead of bare
  code-formatted paths.
- For tracked repo entrypoints with human-navigation value, link stable non-Markdown files too (for
  example `.toml`, `.yaml`, `.yml`, `.py`, `.json`, `.ini`, `.txt`, `justfile`, `Dockerfile`).
- Never embed host-specific absolute filesystem paths such as Windows user-home or POSIX home-
  directory paths in tracked docs; use repo-relative links or neutral placeholders instead.
- Avoid linking to directories; link to a specific file (e.g., `EXAMPLES.md`).
- External links should be stable, official sources.

---

## Sphinx Compatibility

- Keep Sphinx/MyST directives out of `.md` (no toctree/include directive blocks).
- If you need Sphinx-only features, place them in `.rst` files.

---

## Tooling Baseline (Repo Standard)

These are already wired into the repo and are the default path:

- Format: `di-effect docs format markdown` (mdformat).
- Format lint (SSOT): `di-effect docs check content doc-format`.
- Markdown lint: `di-effect docs check quality markdown-lint` (markdownlint-cli2, config
  [`.config/lint/markdown/.markdownlint-cli2.yaml`][config-markdownlint-cli2]).
- Structure lint: `di-effect docs check content markdown-structure` (thematic breaks + table
  structure).
- Mermaid render: `di-effect docs check quality mermaid-render --root docs` (config
  [`.config/lint/markdown/mermaid.json`](../../../.config/lint/markdown/mermaid.json)).
- Link check: `di-effect docs check links`.
- Doc path guidance: `di-effect docs check governance path-guidance`.
- External link check: `lychee` (config
  [`.config/tooling/docs/lychee.toml`](../../../.config/tooling/docs/lychee.toml), required for full
  doc checks).
- Spelling: `codespell` (config
  [`.config/lint/prose/codespell.ini`](../../../.config/lint/prose/codespell.ini)).
- Prose lint: `di-effect docs check prose --include-ssot` (config
  [`.config/lint/prose/vale.ini`](../../../.config/lint/prose/vale.ini)).
- Size check: `di-effect docs check quality doc-size`.
- EOF cleanup: `pre-commit run end-of-file-fixer --all-files` (preferred).
- Line endings: `pre-commit run mixed-line-ending --all-files` (preferred).
- Thematic breaks: `mdformat` (no custom fixer required).
- Docs index: `di-effect docs toctree`.
- Full gate: `di-effect docs check run`.
- Governance policy: [`.config/tooling/docs/governance.toml`][policy-governance].
- Freshness gate: `di-effect docs check quality doc-freshness`.
- Auto blocks: `di-effect docs auto-blocks`.
- Table and markdown normalization (SSOT): `di-effect docs format markdown --include-ssot`.

Notes:

- mdformat includes [`docs/`](../../README.md) by default; use `--exclude-ssot` to skip canonical
  docs.
- Pre-commit hooks are configured in [`.pre-commit-config.yaml`](../../../.pre-commit-config.yaml).
- markdownlint-cli2 requires config filenames to end with `.markdownlint-cli2.*`; we use
  [`.config/lint/markdown/.markdownlint-cli2.yaml`][config-markdownlint-cli2] as the canonical
  dotfile name (stable; do not rename or relocate).
- Mermaid render supports cache + parallel jobs: `--jobs`, `--cache/--no-cache`.
- Set `DI_EFFECT_MERMAID_JOBS=16` locally to maximize throughput; set `DI_EFFECT_MERMAID_CACHE=0` to
  force full re-renders. Use `DI_EFFECT_MERMAID_JOBS_MIN` and `DI_EFFECT_MERMAID_JOBS_MAX` to tune
  auto-scaling defaults when `--jobs`/`DI_EFFECT_MERMAID_JOBS` are not set.
- `di-effect docs check run`/`di-effect policy run` accept `--mermaid-jobs` and
  `--mermaid-cache/--no-mermaid-cache` passthroughs.
- Override Mermaid CLI config with `--mermaid-config` for non-default themes or settings.
- Mermaid render requires mermaid-cli (`mmdc`) or an `npx`-resolvable install.
- `di-effect docs check run` runs codespell + vale when available; lychee is required and fails doc
  checks when missing.

---

## Recommended Modern Tools (Optional)

- `cspell`: spelling checks across docs and code (alternative to codespell).
- `textlint`: optional prose linting for multilingual docs (use only if Vale rules are
  insufficient).

Use these if you want stricter editorial enforcement beyond the repo baseline.

---

## Best Practice Workflow

1. Draft content with the structure rules above.
1. Run `pre-commit run end-of-file-fixer --all-files`.
1. Run `di-effect docs format markdown`.
1. Run `di-effect docs toctree`.
1. Run `di-effect docs check run`.
1. Fix any SSOT-specific warnings from `check_doc_format`.
1. Keep links relative and avoid directory links.

[config-markdownlint-cli2]: ../../../.config/lint/markdown/.markdownlint-cli2.yaml
[guide-readme]: ../data-platform/README.md#data-platform---overview
[implementation-content]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/content.py
[implementation-main]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/automation/auto_blocks/__main__.py
[implementation-placeholders]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/quality/placeholders.py
[implementation-quality]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py
[policy-doc-naming]: ../../../.config/tooling/repo/doc_naming.toml
[policy-doc-native-markdown]: ../../../.config/tooling/repo/doc_native_markdown.toml
[policy-governance]: ../../../.config/tooling/docs/governance.toml
