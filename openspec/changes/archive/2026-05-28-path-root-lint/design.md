# Design: Path Current Directory Lint

---

## Decision

Use the standard-library `Path()` form for the current directory instead of `Path('.')`.

This is the smallest repair because it keeps the default root as the current directory, satisfies
strict Ruff `PTH201`, and avoids adding a lint exception for a fixable expression.

---

## Boundary

- The reference-label validator still delegates path selection to `selected_markdown_paths`.
- The default scan scope remains governed by the document-lifecycle contract.
- Strict audit policy remains the proof-lane authority; this change does not alter the gate graph.

---

## Validation

- Focused reference-label tests prove behavior remains unchanged.
- `ruff check ... --select PTH201` proves the failed diagnostic is removed.
- `di-effect repo check quality strict-audits --mode ruff --no-cache` proves the full strict Ruff
  lane is clean before publication retry.
