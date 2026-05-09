# Tasks: extract-python-ast-resolution-kernel

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-05-06

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Route this resolution slice to `proof-lane-execution` instead of opening a new capability.
- [x] 0.2 Keep the scope limited to AST import/call resolution helpers and exclude rule-engine work.
- [x] 0.3 Keep `check_compat_capability_authority.py` out of this batch even though it has adjacent
  logic.

---

## Implementation

- [x] 1.1 Add `di_effect_tooling.repo.python_ast_resolution` with import alias, attribute-chain,
  direct-call, and call-argument helpers.
- [x] 1.2 Refactor

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
  ```

  to reuse the shared resolution helper while preserving issue wording.

- [x] 1.3 Add or adjust focused unit tests for the shared resolution helper and preserved
  mapping-helper proof behavior.

---

## Validation

- [x] 2.1 Run focused pytest for `test_python_ast_resolution.py` and
  `test_check_mapping_helper_usage.py`.
- [x] 2.2 Run focused `ruff check`, `openspec validate --changes`, and `git diff --check`.

---

## Closeout

- [x] 3.1 Archive the active change after implementation is integrated and validated.
