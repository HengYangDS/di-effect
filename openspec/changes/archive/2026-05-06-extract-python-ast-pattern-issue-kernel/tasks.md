# Tasks: extract-python-ast-pattern-issue-kernel

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-05-06

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm the remaining hotspot is the generic-helper pattern shell rather than rule
  semantics.
- [x] 0.2 Route this slice to `proof-lane-execution` instead of opening a new capability.
- [x] 0.3 Keep DSL / rule-engine work explicitly out of scope.

---

## Implementation

- [x] 1.1 Add `di_effect_tooling.repo.python_ast_patterns` for ordered import, attribute-call, and
  single-hop private-wrapper issue matching.
- [x] 1.2 Refactor

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
  ```

  to express generic-helper checks as an ordered rule list over the shared pattern helper.

- [x] 1.3 Add or adjust focused unit tests for the new pattern helper and preserved checker
  behavior.

---

## Validation

- [x] 2.1 Run focused `ruff check` and focused `pytest` for the pattern helper and
  `check_mapping_helper_usage.py`.
- [x] 2.2 Run `openspec validate --changes` plus scoped `git diff --check` after artifacts land.

---

## Closeout

- [x] 3.1 Archive the active change after implementation is integrated and validated.
