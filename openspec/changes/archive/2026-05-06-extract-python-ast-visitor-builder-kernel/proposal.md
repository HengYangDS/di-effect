# Proposal: extract-python-ast-visitor-builder-kernel

---

## Why

`check_mapping_helper_usage.py` already owns a shared visitor-builder runtime in
`di_effect_tooling.repo.python_ast_collectors.collect_visitor_issues`, but the checker still kept
multiple local shells that repeated the same mechanics:

- build one visitor from one parsed module
- visit the module tree
- return `visitor.issues`

That shell is structural rather than semantic. Keeping it inline leaves the checker larger than the
rules it protects and makes the convergence path noisier than it needs to be.

---

## What Changes

In scope:

- Refactor

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
  ```

  to reuse the shared `collect_visitor_issues` runtime across visitor-based proof collectors.

- Add focused collector-runtime tests that prove builder dispatch and governed filtering behavior.
- Add the OpenSpec delta for `proof-lane-execution`.

Out of scope:

- Changing issue wording, allowed paths, scan roots, or collector order.
- Adding a new AST framework, DSL, CEL, CUE, or OPA/Rego layer.
- Reworking visitor rule semantics or moving policy-specific visitor classes out of the checker.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=python-ast-visitor-builder-kernel; reuse=extend; change=Python AST
  proof lanes may reuse one shared visitor-builder collector runtime for per-module issue visitors
  while preserving existing visitor classes, diagnostics, and collector ordering;
  facet:lifecycle=runtime,validation; facet:surface=cli; facet:consumer=human,agent;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    openspec/changes/extract-python-ast-visitor-builder-kernel/specs/proof-lane-execution/spec.md
    ```

  - `openspec/changes/extract-python-ast-visitor-builder-kernel/design.md`
  - `openspec/changes/extract-python-ast-visitor-builder-kernel/tasks.md`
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

  - This is an internal proof-runtime reuse slice only; the checker entrypoint stays stable.
  - Existing issue ordering and wording must remain unchanged because focused checker tests assert
    exact diagnostics.
