# Proposal: extract-python-ast-pattern-family-kernel

---

## Why

`check_mapping_helper_usage.py` already reuses the shared AST pattern runtime, but its
generic-helper branch still kept two local mechanical shells:

- expand one policy row into paired `from ... import ...` and `module_alias.attribute(...)` rules
- resolve canonical helper names from either direct function aliases or module-backed attribute
  calls for single-hop private-wrapper detection

Those mechanics are not mapping-helper policy. Leaving them inline keeps the checker larger than the
rule table it owns.

---

## What Changes

In scope:

- Extend `di_effect_tooling.repo.python_ast_patterns` with import-plus-attribute family expansion
  and direct-or-attribute helper-name resolution helpers.
- Refactor the generic-helper branch in

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
  ```

  to keep local policy rows while delegating those mechanics to the shared pattern helper.

- Add focused unit tests for the new pattern-family helpers while preserving current checker
  diagnostics.
- Add the OpenSpec delta for `proof-lane-execution`.

Out of scope:

- Changing issue wording, allowed paths, scan roots, or collector order.
- Moving mapping-helper policy tables into another file or external DSL.
- Introducing CEL, CUE, OPA/Rego, or another rule-engine layer.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=python-ast-pattern-family-kernel; reuse=extend; change=Python AST
  proof lanes may derive repeated import-plus-attribute rule families and direct-or-attribute
  helper-name resolution from one shared pattern helper while preserving existing local policy rows
  and diagnostics; facet:lifecycle=runtime,validation; facet:surface=cli;
  facet:consumer=human,agent; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    openspec/changes/extract-python-ast-pattern-family-kernel/specs/proof-lane-execution/spec.md
    ```

  - `openspec/changes/extract-python-ast-pattern-family-kernel/design.md`
  - `openspec/changes/extract-python-ast-pattern-family-kernel/tasks.md`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/python_ast_patterns.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
    ```

  - `tests/unit/di_effect_tooling/test_python_ast_patterns.py`
  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/surfaces/test_text_boundary_usage_collection_rules.py
    ```

- Interfaces, migrations, or operational risks:

  - This is an internal proof-runtime extraction only; the checker entrypoint stays stable.
  - Existing issue wording and ordered output must remain unchanged because focused tests assert on
    exact diagnostics.
