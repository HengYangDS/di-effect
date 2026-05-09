# Tasks: extract-python-ast-alias-family-kernel

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-05-06

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm the remaining hotspot is repeated alias-family binding rather than rule semantics.
- [x] 0.2 Route this slice to `proof-lane-execution` instead of opening a new capability.
- [x] 0.3 Keep DSL / rule-engine work explicitly out of scope.

---

## Implementation

- [x] 1.1 Add bound alias-family resolver builders to
  `di_effect_tooling.repo.python_ast_resolution`.
- [x] 1.2 Refactor

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
  ```

  to use prebound alias-family resolvers while preserving issue behavior.

- [x] 1.3 Add or adjust focused unit tests for the new bound resolver layer and preserved checker
  behavior.

---

## Validation

- [x] 2.1 Run focused `ruff check` and focused `pytest` for the resolution helper and
  `check_mapping_helper_usage.py`.
- [x] 2.2 Run `openspec validate --changes` plus scoped `git diff --check` after artifacts land.

---

## Closeout

- [x] 3.1 Archive the active change after implementation is integrated and validated.
