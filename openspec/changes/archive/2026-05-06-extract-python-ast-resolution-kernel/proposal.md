# Proposal: extract-python-ast-resolution-kernel

---

## Why

After file-scan extraction and taint-scope extraction,

```text
packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
```

still carries a dense block of repeated import-alias collectors, dotted-attribute walkers, direct
`module.function(...)` call matchers, and positional-or-keyword argument readers. Those helpers are
infrastructure, not mapping-helper policy.

Keeping that resolution layer inline makes the proof gate hard to compress further and leaves the
same low-level AST name resolution patterns ready to reappear in subsequent proof checks.

---

## What Changes

In scope:

- Add one shared `di_effect_tooling.repo.python_ast_resolution` helper for import alias discovery,
  dotted attribute resolution, direct call matching, and positional-or-keyword argument lookup.
- Refactor

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
  ```

  to reuse that shared resolution layer.

- Add focused unit tests for the new resolution helper while preserving current proof diagnostics.
- Add the OpenSpec delta for `proof-lane-execution`.

Out of scope:

- Changing mapping-helper rule semantics, issue wording, or scan roots.
- Adopting a DSL, CEL, CUE, OPA/Rego, or another rule engine.
- Refactoring unrelated proof checks into the new helper in the same slice.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=python-ast-resolution-kernel; reuse=extend; change=Python AST
  proof lanes may derive import alias discovery, dotted attribute resolution, direct call matching,
  and positional-or-keyword call argument lookup from one shared runtime helper while preserving
  existing rule predicates and diagnostics; facet:lifecycle=runtime,validation; facet:surface=cli;
  facet:consumer=human,agent; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    openspec/changes/extract-python-ast-resolution-kernel/specs/proof-lane-execution/spec.md
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/python_ast_resolution.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
    ```

  - `tests/unit/di_effect_tooling/test_python_ast_resolution.py`
  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/surfaces/test_text_boundary_usage_collection_rules.py
    ```

- Interfaces, migrations, or operational risks:

  - This is an internal proof-runtime extraction only; CLI surfaces stay stable.
  - Existing diagnostics and line numbers must remain unchanged because focused tests assert on them
    directly.
