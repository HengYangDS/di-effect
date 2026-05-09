# Tasks: extract-python-ast-pattern-collector-kernel

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-05-06

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm the remaining hotspot is the parsed-module pattern dispatch shell rather than
  pattern semantics.
- [x] 0.2 Route this slice to `proof-lane-execution` instead of opening a new capability.
- [x] 0.3 Keep DSL / rule-engine work explicitly out of scope.

---

## Implementation

- [x] 1.1 Add `collect_pattern_rule_issues(...)` to `di_effect_tooling.repo.python_ast_collectors`.
- [x] 1.2 Refactor `_collect_generic_helper_issues` in

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
  ```

  to reuse the shared runtime.

- [x] 1.3 Add or adjust focused tests for the shared pattern-collector runtime and preserved checker
  behavior.

---

## Validation

- [x] 2.1 Run focused `ruff check` and focused `pytest` for collector runtime and
  `check_mapping_helper_usage.py`.
- [x] 2.2 Run `openspec validate --changes` plus scoped `git diff --check` after artifacts land.

---

## Closeout

- [x] 3.1 Archive the active change after implementation is integrated and validated.
