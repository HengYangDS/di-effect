# Design: Import Style Task Convergence

---

## Decision

Use the existing import-style and convergence-shape checkers with their proof-lane requirements. The
implementation changes the offending test import from a parent-package projection to the canonical
full-module namespace binding, and removes one completion-claims helper that only forwarded to
`git_ref_exists`.

## Rationale

The failures were not missing parser behavior or missing test harness features. The checkers already
reported the exact canonical import form and the private passthrough shape, and the protected
publication lane already runs those checks. The smallest durable fix is to make the code obey the
existing rules and record the concrete regression shapes in the proof-lane spec.

## Validation

- Run the focused import-style check against the changed test.
- Run convergence-shape through the fast-cached policy gate.
- Run the focused task-convergence pytest file.
- Run changed-scope Python layout gates.
- Run OpenSpec validation and spec-delta checks before archive.
