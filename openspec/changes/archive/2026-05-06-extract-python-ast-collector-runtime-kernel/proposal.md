# Proposal: extract-python-ast-collector-runtime-kernel

---

## Why

`check_mapping_helper_usage.py` already shed file-scan, taint-scope, and name-resolution mechanics,
but it still hand-rolls the next layer up: governed root filtering, parsed-module visitor dispatch,
and boundary-parse collector plumbing. That shell is structural, not policy.

Keeping those mechanics inline makes subsequent compaction slower, leaves issue-ordering logic
implicit, and encourages the same collector boilerplate to reappear in adjacent proof checks. This
slice extracts only that orchestration layer while preserving the checker as the rule host.

---

## What Changes

In scope:

- Add one shared `di_effect_tooling.repo.python_ast_collectors` helper for governed Python path
  filtering, parsed-module issue collection, and reusable boundary-parse visitor orchestration.
- Refactor

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
  ```

  to reuse that runtime while preserving issue labels, scan roots, allowlists, and collector order.

- Add focused unit tests for the shared collector runtime and the checker collector registry.
- Add the OpenSpec delta for `proof-lane-execution`.

Out of scope:

- Changing mapping-helper rule semantics, issue wording, or CLI entrypoints.
- Refactoring `check_compat_capability_authority.py` or other proof checks in the same batch.
- Introducing CEL, CUE, OPA/Rego, or another rule engine / DSL for this proof lane.
- Folding `_collect_generic_helper_issues` into the same extraction beyond what is necessary for the
  shared collector runtime.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=python-ast-collector-runtime-kernel; reuse=extend; change=Python
  AST proof lanes may derive governed root filtering, parsed-module visitor dispatch, and
  boundary-parse collector orchestration from one shared runtime helper while preserving existing
  proof entrypoints, issue ordering, and diagnostics; facet:lifecycle=runtime,validation;
  facet:surface=cli; facet:consumer=human,agent; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    openspec/changes/extract-python-ast-collector-runtime-kernel/specs/proof-lane-execution/spec.md
    ```

  - `openspec/changes/extract-python-ast-collector-runtime-kernel/design.md`
  - `openspec/changes/extract-python-ast-collector-runtime-kernel/tasks.md`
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

  - This is an internal proof-runtime extraction only; CLI surfaces and policy contracts stay
    stable.
  - Collector order must remain explicit because focused mapping-helper tests assert exact ordered
    diagnostics.
