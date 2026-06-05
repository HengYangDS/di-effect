# Proposal: Changed Tests Unique Basetemp

---

## Why

Protected-branch pre-push failed in the changed-tests stage with multiple `tmp_path` fixture setup
errors. The failing paths were all under one delegated pytest basetemp tree, and the shared parent
directory disappeared while xdist workers were still creating test temp directories.

The current `di-effect test changed` runtime forces every delegated test run to use the same
`--basetemp var/tmp/pytest`. That overrides `di-effect test run`'s run-specific basetemp selection
and creates a cleanup race for concurrent or overlapping local proof runs.

## What Changes

In scope:

- Remove the changed-tests hardcoded `--basetemp var/tmp/pytest` override.
- Let `di-effect test run` own run-specific pytest basetemp selection.
- Add a regression test that captures the delegated command and rejects the shared basetemp
  override.
- Update the proof-lane contract that previously required the shared basetemp.

Out of scope:

- Changing xdist worker count.
- Disabling changed-tests in pre-push.
- Cleaning or deleting unrelated task worktrees.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=changed-tests-basetemp-isolation; reuse=extend; change=Changed
  tests delegate pytest basetemp ownership to run-specific test-runner isolation instead of forcing
  a shared temp root; facet:lifecycle=validation; facet:surface=cli; facet:authority=repo-local

## Impact

- `packages/di-effect-tooling/src/di_effect_tooling/tests/changed/runtime.py`
- `tests/unit/di_effect_tooling/tests/changed/test_runtime.py`
- `openspec/specs/proof-lane-execution/spec.md`
