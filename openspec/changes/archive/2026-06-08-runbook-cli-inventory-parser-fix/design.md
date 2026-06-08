# Design: runbook-cli-inventory-parser-fix-20260608

## Decision

Keep generated inventory blocks as the preferred authority when both `CLI-INVENTORY` markers are
present, but let proof fixtures use a plain markdown table when no markers are present.

---

## Parser Boundary

Half-marked content remains invalid and returns no rows. This preserves fail-closed behavior for
broken generated blocks while allowing curated tests to exercise the row parser without rendering a
full generated block.

---

## Validation

The change is validated by focused runbook inventory tests, OpenSpec checks, and targeted ruff/ty
checks for the parser module.
