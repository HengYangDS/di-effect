# Tasks: close-kernel-convergence-import-residue

---

## Status

- State: in_progress
- Progress: 5/5 completed
- Last Updated: 2026-05-11

---

## Change Preparation

- [x] 0.1 Route the residual import cleanup to `package-isolation`.
- [x] 0.2 Confirm the change only closes public import contract residue.

## Implementation

- [x] 1.1 Update documentation examples to import `Computation` from
  `di_effect_core.computation.core`.
- [x] 1.2 Update injector tests to import `Computation` from
  `di_effect_core.computation.core`.

## Validation

- [x] 2.1 Run focused public import contract validation for the touched docs and tests.
