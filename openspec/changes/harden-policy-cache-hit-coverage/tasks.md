# Tasks: Harden Policy Cache Hit Coverage

---

## Status

- State: active
- Progress: 8/9 completed
- Last Updated: 2026-05-22

---

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm design decisions for target ownership and preflight boundaries.

---

## Implementation

- [x] 1.1 Add safe `mypy` full-config cache handling for no-explicit-target runs.
- [x] 1.2 Expand `pydoclint` directory/default targets before scoped cache evaluation.
- [x] 1.3 Align Python policy preflight cache probes with CLI target semantics.

---

## Validation

- [x] 2.1 Run focused unit tests for `mypy`, `pydoclint`, and Python preflight cache probes.
- [x] 2.2 Run OpenSpec validation and changed-scope policy proof.
- [ ] 2.3 Run closeout, push, and remote CI without skip.
