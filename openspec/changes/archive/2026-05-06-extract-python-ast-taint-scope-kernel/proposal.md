# Proposal: extract-python-ast-taint-scope-kernel

---

## Why

```text
packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
```

now reuses one shared filesystem-backed AST scan runtime, but it still carries repeated visitor
mechanics for inherited scopes, assignment taint propagation, and issue formatting. The remaining
duplication is structural rather than semantic.

Keeping that machinery inline makes the proof gate larger than its rules, raises the cost of
subsequent convergence, and obscures the stable distinction between rule predicates and AST state
plumbing.

---

## What Changes

In scope:

- Add one shared `di_effect_tooling.repo.python_ast_taint` helper module for inherited scope stacks,
  assignment-target name extraction, and issue-collecting visitor shells.
- Refactor

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
  ```

  to reuse the shared visitor mechanics for line-read, direct-text, JSON-write, TOML-write, and
  boundary-parse checks.

- Reuse the shared assignment-target helper from `di_effect_tooling.repo.python_ast_scan` where it
  already duplicates the same AST target walk.
- Add focused unit tests that preserve current diagnostics and scope behavior.
- Add the OpenSpec delta for `proof-lane-execution`.

Out of scope:

- Changing mapping-helper policy semantics, issue wording, or checker entrypoints.
- Moving this proof lane onto CEL, CUE, OPA/Rego, or another rule-engine substrate.
- Refactoring unrelated proof checks in the same batch.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=python-ast-taint-scope-kernel; reuse=extend; change=Python AST
  proof visitors may derive inherited scope handling, target-name propagation, and issue collection
  from one shared runtime helper while preserving existing proof diagnostics and local rule
  matchers; facet:lifecycle=runtime,validation; facet:surface=cli; facet:consumer=human,agent;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    openspec/changes/extract-python-ast-taint-scope-kernel/specs/proof-lane-execution/spec.md
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/python_ast_taint.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/python_ast_scan.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
    ```

  - `tests/unit/di_effect_tooling/test_python_ast_taint.py`
  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/surfaces/test_text_boundary_usage_collection_rules.py
    ```

- Interfaces, migrations, or operational risks:

  - This is an internal proof-runtime extraction only; CLI surfaces and policy contracts stay
    stable.
  - Issue text and source line mapping must remain unchanged because focused tests assert on them
    directly.
