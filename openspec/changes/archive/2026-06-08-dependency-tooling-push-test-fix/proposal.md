# Proposal: Dependency Tooling Push Test Fix

## Why

The maintainer push gate reached the changed-tests proof lane and found two deterministic test
contract gaps:

- the module dependency contract fixture did not include the newly declared
  `repo.task_branch -> repo.openspec_spec` dependency edge
- the BOM Cyclopts entrypoint test used the shared pre-push scoped-target cache path, so a real
  pre-push run expanded the captured path list with unrelated changed-scope entries

Both failures block maintainer publication even though the runtime contract and focused gates are
already correct.

## What Changes

- Update the module dependency contract unit fixture to include the OpenSpec spec dependency edge.
- Isolate the BOM Cyclopts entrypoint test from repository scoped-target cache state by using a
  temporary targets-file path.
- Keep the tested BOM runtime behavior unchanged: explicit paths still merge with an optional
  targets file when that file exists.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=push-gate-test-isolation; reuse=extend; change=push proof-lane
  tests must keep fixtures aligned with declared dependency contracts and avoid shared scoped-target
  cache state when asserting explicit CLI paths; facet:surface=cli; facet:lifecycle=validation;
  facet:authority=repo-local

## Non-Goals

- No change to BOM scanning behavior.
- No change to scoped-target expansion semantics.
- No change to task-branch or submit-branch publication policy.

## Impact

- Maintainer push changed-tests can evaluate the dependency/tooling upgrade stack without failing on
  stale fixture data or environment-sensitive scoped-target assertions.
