# Design: Fix Pre-Push Portability Import

---

## Context

The full pre-push policy includes portability import checks across changed files. The check rejected
`from typing import Protocol` because the repository compatibility boundary requires
`typing_extensions` for that typing surface.

---

## Decisions

- Keep the helper's protocol-based typing shape.
- Import `Protocol` from `typing_extensions` so the helper satisfies the runtime floor portability
  contract.
- Preserve the existing pre-push policy behavior.

---

## Validation

- Run focused Ruff format/check for `tests/_cli_output.py`.
- Run portability imports on changed scope.
- Run focused CLI helper tests.
- Archive the OpenSpec change before closeout.
