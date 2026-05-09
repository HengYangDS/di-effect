# Tasks: extract-python-ast-taint-scope-kernel

---

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-05-06

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Route this visitor-mechanics slice to `proof-lane-execution` instead of opening a new
  capability.
- [x] 0.2 Confirm the previous `python_ast_files` extraction is complete and this change only owns
  the remaining taint/scope kernel.
- [x] 0.3 Record the explicit rejection of new rule-engine or DSL adoption for this slice.

---

## Implementation

- [x] 1.1 Add `di_effect_tooling.repo.python_ast_taint` with inherited-scope, target-name, and
  issue-collection helpers.
- [x] 1.2 Reuse the shared target-name helper from `di_effect_tooling.repo.python_ast_scan`.
- [x] 1.3 Refactor

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
  ```

  visitors onto the shared taint kernel while preserving issue wording.

- [x] 1.4 Add or adjust focused unit tests for the shared helper and preserved mapping-helper proof
  behavior.

---

## Validation

- [x] 2.1 Run focused pytest for `test_python_ast_taint.py` and
  `test_check_mapping_helper_usage.py`.
- [x] 2.2 Run focused `ruff check`, `openspec validate --changes`, and `git diff --check`.

---

## Closeout

- [x] 3.1 Archive the active change after implementation is integrated and validated.
