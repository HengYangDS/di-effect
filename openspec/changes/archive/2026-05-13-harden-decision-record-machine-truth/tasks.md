# Tasks: Harden Decision Record Machine Truth

---

## Status

- State: implemented
- Progress: 12/12 completed
- Last Updated: 2026-05-13

---

## Change Preparation

- [x] 0.1 Confirm ADR/DEC frontmatter convergence state on current `dev`.
- [x] 0.2 Confirm remaining split-authority surfaces in artifact generation and link impact rows.
- [x] 0.3 Record OpenSpec scope under `document-lifecycle`.

---

## Implementation

- [x] 1.1 Enforce canonical decision frontmatter field order.
- [x] 1.2 Enforce one blank line between frontmatter and H1.
- [x] 1.3 Derive generated decision artifact metadata from frontmatter.
- [x] 1.4 Reject placeholder or generic implementation-link impact cells.
- [x] 1.5 Replace generic ADR/DEC implementation-link impact text with concrete authority text.
- [x] 1.6 Update ADR/DEC operating docs and closeout backlog truth.

---

## Validation

- [x] 2.1 Add focused unit coverage for frontmatter order, spacing, artifacts, and impact text.
- [x] 2.2 Run ADR/DEC metadata, artifact, integrity, and implementation-link checks.
- [x] 2.3 Run OpenSpec, docs, ruff, mypy, and changed-scope closeout gates.
