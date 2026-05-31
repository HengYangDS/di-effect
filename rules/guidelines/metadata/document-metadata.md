# Document Metadata

- **Status**: Active
- **Version**: v11.34 2026-03-31
- **Last Updated**: 2026-04-21
- **Scope**: This repository (di-effect)
- **Primary Audience**: Engineers (agents and humans)

---

## Contract

| Field     | Resolution                                                                                                                          |
| --------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| Authority | [Docs Index](../../../docs/README.md), [Development Guidelines](../../guidelines.md), and SSOT metadata checks.                     |
| Trigger   | A governed SSOT markdown document is created, split, moved, or edited in a way that changes metadata.                               |
| Action    | Keep exactly one parser-stable metadata block immediately after H1 and keep reference-map ownership explicit.                       |
| Evidence  | `di-effect docs check quality ssot-metadata`, `di-effect docs check fast`, and registry/catalog projection checks when docs change. |
| Stop      | Missing required key, duplicated metadata in body, non-parser-stable block shape, stale reference map, or unregistered doc drift.   |

---

## Required SSOT Metadata Block

For governed SSOT markdown under `docs/`, place exactly one metadata block immediately after the H1.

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
- Declaring `Status`, `Last Updated`/`Date`, or `Reference map` again subsequent in the body as a
  substitute for the top metadata block.

---

## Validation

- Focused lint: `di-effect docs check quality ssot-metadata`
- Full scan: `di-effect docs check quality ssot-metadata --all --warn-only`
- Fast doc lane: `di-effect docs check fast`
