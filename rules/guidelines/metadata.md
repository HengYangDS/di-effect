# Document Metadata

- **Status**: Active
- **Version**: v11.34 2026-03-31
- **Last Updated**: 2026-03-31
- **Scope**: This repository (di-effect)
- **Primary Audience**: Engineers (agents and humans)

---

## Purpose

Define the parser-stable metadata contract for governed SSOT markdown.

---

## Required SSOT Metadata Block

For governed SSOT markdown under `docs/`, place exactly one metadata block immediately after the
H1.

- Start the block at the first non-blank line after the H1.
- Use top-level single-line bullets only: `- **Key**: value`.
- Required keys: `Status`, `Last Updated` or `Date`, and `Reference map`.
- Keep optional metadata fields in the same block after the required keys.
- Point `Reference map` at the owning index, domain map, or parent entry document for split
  sections.
- End the block before the first paragraph, table, quote, code fence, or section heading.

---

## Disallowed Shapes

- Introductory body text before the metadata block.
- Indented continuation lines under a metadata bullet.
- Tables, callouts, or fenced blocks inside the metadata block.
- Declaring `Status`, `Last Updated`/`Date`, or `Reference map` again later in the body as a
  substitute for the top metadata block.

---

## Validation

- Focused lint: `python -m scripts.checks.check_ssot_metadata`
- Full scan: `python -m scripts.checks.check_ssot_metadata --all --warn-only`
- Fast doc lane: `python -m scripts.run.run_doc_checks_fast`
