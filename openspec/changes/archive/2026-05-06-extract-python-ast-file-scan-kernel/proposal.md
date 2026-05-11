# Proposal: extract-python-ast-file-scan-kernel

---

## Why

Several proof checks still hand-roll the same filesystem-backed Python AST scan loop:

- iterate Python files under governed roots
- optionally include extensionless hook entrypoints
- parse source into `ast`
- report `parse error:` diagnostics consistently
- instantiate a visitor or collector for each module

That loop lives inline inside `check_mapping_helper_usage.py` and partly inside
`di_effect_tooling.repo.toml_parser_usage`. It is infrastructure, not proof logic.

Keeping that machinery duplicated makes each proof gate larger than its rule set and slows
subsequent convergence across the package-owned command checks.

---

## What Changes

In scope:

- Add a shared `di_effect_tooling.repo.python_ast_files` support module for filesystem-backed Python
  module iteration, parsing, and issue collection.
- Refactor `di_effect_tooling.repo.toml_parser_usage` to use the shared AST file-scan kernel.
- Refactor

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
  ```

  to use the shared kernel and collapse its repeated parse/visitor dispatch loops.

- Add focused unit tests for the new shared kernel and preserved proof behavior.
- Add the OpenSpec delta for `proof-lane-execution`.

Out of scope:

- Changing mapping-helper rule semantics or diagnostics.
- Replacing the repository's AST-based proof checks with a new third-party framework.
- Converging unrelated large scripts in the same batch.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=python-ast-file-scan-kernel; reuse=extend;
  change=filesystem-backed Python proof lanes may derive path iteration, module parsing, and
  parse-error collection from one shared runtime helper while preserving their existing CLI
  entrypoints and diagnostics; facet:lifecycle=runtime,validation; facet:surface=cli;
  facet:consumer=human,agent; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    openspec/changes/extract-python-ast-file-scan-kernel/specs/proof-lane-execution/spec.md
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/python_ast_files.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/toml_parser_usage.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
    ```

  - `tests/unit/di_effect_tooling/test_python_ast_files.py`
  - Path:

    ```text
    tests/unit/di_effect_tooling/docs/checks/commands/content/tooling/helpers/test_toml_helper_usage.py
    ```

  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/surfaces/test_text_boundary_usage_collection_rules.py
    ```

- Interfaces, migrations, or operational risks:

  - This is an internal runtime extraction only; no CLI surface or policy override contract changes.
  - Parse-error wording must remain stable because several proof tests assert on it directly.
