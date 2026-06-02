# Proposal: CLI Cyclopts Boundary Path Leaf Test Coverage

---

## Why

`repo.check.boundaries.execution-surface-private-access` now exposes `main` as a Cyclopts wrapper
and keeps the semantic `RootIssueCheck` declaration as `_CHECK`. One older focused test still
patched `main` as though it were the root issue-check object. The pre-push changed-tests gate caught
that gap before remote publication.

This batch closes that proof gap so the command's path-scope regression test exercises the public
Cyclopts wrapper while patching the semantic check declaration.

## What Changes

In scope:

- Update the execution-surface private-access focused CLI test to patch `_CHECK` instead of `main`.
- Keep the test invoking `module.main([...])` so the public wrapper still proves path-scope
  propagation.
- Record the proof expectation in `runtime-readiness`.

Out of scope:

- Changing command behavior or registry bindings.
- Expanding the Cyclopts migration set.
- Changing CI/runtime/dependency posture.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cli-framework-pilot-boundary-path-leaf-test-coverage; reuse=extend;
  change=focused path-scope tests for the boundary path leaf must patch the semantic root
  issue-check declaration while invoking the public Cyclopts wrapper; facet:surface=cli;
  facet:lifecycle=validation

## Impact

- Tests:

  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/cli/boundaries/test_execution_surface_private_access.py
    ```

- Spec:

  - `openspec/specs/runtime-readiness/spec.md`
