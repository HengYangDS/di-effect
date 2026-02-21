# Documentation Style Guide

- **Status**: Active
- **Last Updated**: 2026-02-21
- **Reference map**: [data platform SSOT](../data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)
- **Back**: [README.md](README.md)

______________________________________________________________________

## Goals

- Make formatting consistent and reviewable.
- Keep diffs small and deterministic.
- Ensure docs render correctly in GitHub and Sphinx.
- Provide a minimal toolchain that is easy to run locally and in CI.

______________________________________________________________________

## Structure and Layout

### Metadata Block (SSOT)

- Every SSOT doc starts with a title, then the metadata list.
- Use a thematic break after metadata to separate it from content.
- Keep metadata fields consistent: Status, Last Updated, Reference map, Back.

### Headings

- Use a single H1 per document.
- Do not skip heading levels (H2 -> H3 is allowed; H2 -> H4 is not).
- Add a blank line before and after headings.

### Paragraphs and Line Breaks

- Keep paragraphs short; avoid multi-screen paragraphs.
- Use one blank line between paragraphs.
- Do not use trailing spaces for line breaks unless intentional.
- End every file with a single newline; no trailing blank lines.

### Lists

- Indent list items with 2 or 4 spaces; never odd indentation.
- Use a blank line before a list when it follows a paragraph.
- Keep list items consistent in grammar and tense.

### Code Blocks

- Prefer fenced code blocks with a language identifier.
- Do not indent fenced code blocks.
- Keep code examples minimal and runnable.

### Tables

- Include a header row and separator row.
- Keep column counts consistent across rows.
- Avoid tables wider than 120 characters.

### Thematic Breaks

- Use mdformat canonical thematic breaks (underscore line).
- Do not mix markers; rely on normalization tooling.

______________________________________________________________________

## Linking Rules

- Prefer relative links within the repo.
- In docs under `docs/`, link to `docs/...` or local files to keep Sphinx happy.
- Avoid linking to directories; link to a specific file (e.g., `examples.md`).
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
- Link check: `python scripts/lint/check_doc_links.py`.
- Size check: `python scripts/checks/check_doc_size.py`.
- EOF cleanup: `python scripts/maintenance/normalize_markdown_eof.py`.
- Thematic break cleanup: `python scripts/maintenance/normalize_markdown_thematic_breaks.py`.
- Docs index: `python scripts/maintenance/generate_docs_toctree.py`.
- Full gate: `python -m scripts.run.run_doc_checks`.

Notes:

- mdformat excludes `docs/ssot` by default; use `--include-ssot` only with intent.
- Pre-commit hooks are configured in `.config/.pre-commit-config.yaml`.

______________________________________________________________________

## Recommended Modern Tools (Optional)

- `markdownlint-cli2`: fast linting with configurable rules.
- `vale`: prose linting (terminology and style consistency).
- `cspell`: spelling checks across docs and code.
- `lychee`: link checker with caching and exclusions.

Use these if you want stricter editorial enforcement beyond the repo baseline.

______________________________________________________________________

## Best Practice Workflow

1. Draft content with the structure rules above.
1. Run `python scripts/maintenance/normalize_markdown_eof.py`.
1. Run `python scripts/maintenance/normalize_markdown_thematic_breaks.py`.
1. Run `python scripts/maintenance/generate_docs_toctree.py`.
1. Run `python -m scripts.run.run_markdown_format`.
1. Run `python -m scripts.run.run_doc_checks`.
1. Fix any SSOT-specific warnings from `check_doc_format`.
1. Keep links relative and avoid directory links.
