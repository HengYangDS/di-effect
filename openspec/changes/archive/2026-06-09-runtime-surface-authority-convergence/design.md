# Design: runtime-surface-authority-convergence

---

## Boundary

The cleanup removes obsolete active entities instead of renaming them. Current behavior is expressed
through positive authorities:

- Python 3.12-3.14 runtime window.
- Canonical package-owner imports and package-local dependencies.
- Current optional Pydantic family with `model_validate`.
- Post-LTS target topology and proof refs for future execution boundaries.
- Archived extraction evidence as non-executable history only.

No compatibility wrapper, command alias, forwarding module, or historical ledger remains as an
active
control-plane input.

## Guardrail

Negative checks can still reject classes of obsolete behavior, but active human and agent surfaces
must not require remembering named removed systems. When a check needs a forbidden literal, it
belongs
inside a focused machine policy or negative fixture, not in general guidance.
