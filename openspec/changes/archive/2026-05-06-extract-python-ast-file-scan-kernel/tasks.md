# Tasks: extract-python-ast-file-scan-kernel

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-05-06

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm the previous `datafy-mapping-helper-usage-policy` change is
  implementation-complete and should not absorb more coding scope.
- [x] 0.2 Route this runtime-extraction slice to `proof-lane-execution`.

---

## Implementation

- [x] 1.1 Add `di_effect_tooling.repo.python_ast_files` with focused unit tests.
- [x] 1.2 Refactor `di_effect_tooling.repo.toml_parser_usage` to use the shared AST file-scan
  helper.
- [x] 1.3 Refactor

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
  ```

  to use the shared helper and collapse repeated parse/visitor loops.

- [x] 1.4 Update any affected proof tests while preserving current diagnostics.

---

## Validation

- [x] 2.1 Run focused pytest for `python_ast_files`, docs TOML helper usage, and mapping-helper
  usage.
- [x] 2.2 Run focused `ruff check`, `openspec validate --changes`, and `git diff --check`.

---

## Closeout

- [x] 3.1 Archive the active change after implementation is integrated and validated.
