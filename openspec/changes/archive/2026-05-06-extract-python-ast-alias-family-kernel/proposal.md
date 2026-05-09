# Proposal: extract-python-ast-alias-family-kernel

---

## Why

`check_mapping_helper_usage.py` already reuses the shared Python AST resolution kernel, but it still
wraps that kernel with a long run of one-off alias-family shells:

- projected module-alias families for loaders, workflow jsonio, text IO, hook loaders, JSON, and
  TOML
- imported symbol-alias families for JSON/text/TOML helpers
- one module-bound alias-map resolver for canonical loader helpers

Those wrappers are mechanical specialization, not policy. Leaving them inline keeps the checker
larger than the rules it enforces and makes the remaining proof shell harder to compress.

---

## What Changes

In scope:

- Extend `di_effect_tooling.repo.python_ast_resolution` with bound alias-family resolvers backed by
  the standard-library `functools.partial` runtime.
- Refactor

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
  ```

  to express alias families as prebound resolvers instead of hand-written wrapper functions.

- Add focused unit tests for the bound resolver layer while preserving existing checker behavior.
- Add the OpenSpec delta for `proof-lane-execution`.

Out of scope:

- Changing issue wording, allowed paths, scan roots, or collector order.
- Extracting visitor-builder wrappers or other collector shells in the same slice.
- Introducing CEL, CUE, OPA/Rego, or another DSL / rule-engine layer for this proof lane.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=python-ast-alias-family-kernel; reuse=extend; change=Python AST
  proof lanes may bind repeated projected-module and imported-symbol alias families from one shared
  resolution kernel while preserving existing rule hosts, diagnostics, and local policy choices;
  facet:lifecycle=runtime,validation; facet:surface=cli; facet:consumer=human,agent;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    openspec/changes/extract-python-ast-alias-family-kernel/specs/proof-lane-execution/spec.md
    ```

  - `openspec/changes/extract-python-ast-alias-family-kernel/design.md`
  - `openspec/changes/extract-python-ast-alias-family-kernel/tasks.md`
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

  - This is an internal proof-runtime convergence slice only; the checker entrypoint stays stable.
  - Existing issue wording and ordering must remain unchanged because focused checker tests assert
    on exact diagnostics.
