# Proposal: extract-python-ast-pattern-issue-kernel

---

## Why

`check_mapping_helper_usage.py` now reuses shared file-scan, taint-scope, resolution, collector, and
boundary-parse kernels, but its generic-helper slice still carries repeated `ast.walk` shells for
the same three proof shapes: `from ... import ...`, `module_alias.attribute(...)`, and single-hop
private wrapper forwarding.

Those loops are mechanical, not policy. Keeping them inline makes the checker harder to compress
further and leaves rule ordering implicit rather than declared. This slice extracts only that
pattern-matching layer while preserving existing diagnostics and ordered output.

---

## What Changes

In scope:

- Add one shared `di_effect_tooling.repo.python_ast_patterns` helper for ordered AST issue-pattern
  scanning over import, attribute-call, and single-hop private-wrapper shapes.
- Refactor

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
  ```

  to express generic-helper enforcement as one ordered rule list over the shared pattern helper.

- Add focused unit tests for the new pattern helper while preserving mapping-helper proof behavior.
- Add the OpenSpec delta for `proof-lane-execution`.

Out of scope:

- Changing mapping-helper policy semantics, issue labels, or checker entrypoints.
- Rewriting the generic-helper slice into a DSL, CEL/CUE program, or OPA/Rego policy.
- Refactoring unrelated proof checks in the same batch.
- Archiving previous AST kernel changes in the same slice.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=python-ast-pattern-issue-kernel; reuse=extend; change=Python AST
  proof lanes may derive ordered import, attribute-call, and single-hop private-wrapper issue
  matching from one shared pattern helper while preserving existing proof diagnostics and rule
  sequence; facet:lifecycle=runtime,validation; facet:surface=cli; facet:consumer=human,agent;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    openspec/changes/extract-python-ast-pattern-issue-kernel/specs/proof-lane-execution/spec.md
    ```

  - `openspec/changes/extract-python-ast-pattern-issue-kernel/design.md`
  - `openspec/changes/extract-python-ast-pattern-issue-kernel/tasks.md`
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

  - This is an internal proof-runtime extraction only; CLI surfaces and policy contracts stay
    stable.
  - Ordered issue output must stay stable because focused tests assert exact issue lists.
