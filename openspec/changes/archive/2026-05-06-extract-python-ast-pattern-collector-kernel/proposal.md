# Proposal: extract-python-ast-pattern-collector-kernel

---

## Why

After the pattern-family extraction, the remaining generic-helper collection shell in
`check_mapping_helper_usage.py` still repeated one orchestration step:

- take one `ParsedPythonModule`
- build one ordered pattern-rule sequence for that module
- run `collect_pattern_issues(...)`

That is the pattern analogue of the visitor-builder shell that was already converged into
`python_ast_collectors.py`. Keeping it local leaves the checker with one more mechanical runtime
bridge than necessary.

---

## What Changes

In scope:

- Extend `di_effect_tooling.repo.python_ast_collectors` with a shared pattern-collector runtime for
  governed parsed-module scans.
- Refactor `_collect_generic_helper_issues` in

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
  ```

  to reuse that runtime.

- Add focused collector-runtime tests for governed pattern-rule dispatch.
- Add the OpenSpec delta for `proof-lane-execution`.

Out of scope:

- Changing generic-helper rule semantics, issue wording, or collector order.
- Moving pattern policy rows out of the checker.
- Introducing another rule engine or DSL layer.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=python-ast-pattern-collector-kernel; reuse=extend; change=Python
  AST proof lanes may reuse one shared governed pattern-collector runtime for parsed-module rule
  families while preserving existing rule builders, diagnostics, and collector ordering;
  facet:lifecycle=runtime,validation; facet:surface=cli; facet:consumer=human,agent;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    openspec/changes/extract-python-ast-pattern-collector-kernel/specs/proof-lane-execution/spec.md
    ```

  - `openspec/changes/extract-python-ast-pattern-collector-kernel/design.md`
  - `openspec/changes/extract-python-ast-pattern-collector-kernel/tasks.md`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/python_ast_collectors.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
    ```

  - `tests/unit/di_effect_tooling/test_python_ast_collectors.py`
  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/surfaces/test_text_boundary_usage_collection_rules.py
    ```

- Interfaces, migrations, or operational risks:

  - This is an internal proof-runtime extraction only; the checker entrypoint stays stable.
  - Existing issue wording and ordering must remain unchanged because focused tests assert on exact
    diagnostics.
