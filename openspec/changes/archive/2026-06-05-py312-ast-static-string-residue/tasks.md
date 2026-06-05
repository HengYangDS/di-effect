# Tasks: py312-ast-static-string-residue

---

## Status

- State: archived
- Progress: 3/3 completed
- Last Updated: 2026-06-05

---

## Implementation

- [x] Remove the active `ast.Str` static string fallback from Python AST inspection.
- [x] Add focused coverage that rejects reintroducing the legacy literal-node branch.

---

## Validation

- [x] Run focused AST, portability import, OpenSpec, and residue checks.
