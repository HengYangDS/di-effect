# Design: harness-proof-ref-anchor-validation

---

## Context

Harness map refs carry evidence. Their fragment semantics are local:

- Markdown fragments name headings.
- Harness map JSON fragments name top-level fields.
- Other artifact fragments have no governed local meaning in this harness map.

The previous implementation duplicated path parsing in multiple files and only external
`repo_projection_refs` checked Markdown anchors.

## Decision

- Add one package-local artifact-ref validator for harness map evidence refs.
- Reuse it from external refs, row-content refs, and residue proof refs.
- Keep validation read-only and local.
- Preserve whole-artifact refs without fragments.

## Boundary

This change is intentionally scoped to the agent harness map doctor. It does not become a
repository-wide link checker and does not replace DocOS link validation.
