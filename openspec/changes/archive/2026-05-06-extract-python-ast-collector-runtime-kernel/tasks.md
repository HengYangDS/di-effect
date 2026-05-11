# Tasks: extract-python-ast-collector-runtime-kernel

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-05-06

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm proposal scope stays limited to collector orchestration rather than rule
  semantics.
- [x] 0.2 Route this slice to `proof-lane-execution` instead of opening a new capability.
- [x] 0.3 Record the explicit rejection of CEL, CUE, OPA/Rego, or another DSL for this batch.

---

## Implementation

- [x] 1.1 Add `di_effect_tooling.repo.python_ast_collectors` with governed path filtering,
  parsed-module dispatch, and boundary-parse collector helpers.
- [x] 1.2 Refactor

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
  ```

  to reuse the shared collector runtime while preserving issue wording, allowlists, and collector
  order.

- [x] 1.3 Add or adjust focused unit tests for the new collector runtime and the checker registry.

---

## Validation

- [x] 2.1 Run focused `ruff check` and focused `pytest` for the collector runtime and
  `check_mapping_helper_usage.py`.
- [x] 2.2 Run `openspec validate --changes` plus scoped `git diff --check` after the artifacts are
  in place.

---

## Closeout

- [x] 3.1 Archive the active change after implementation is integrated and validated.
