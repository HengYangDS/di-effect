# Proposal: cyclopts-execution-boundary-fix

## Why

Pre-push changed-tests found that the pydoclint compatibility runner introduced by the Cyclopts
pilot was invoked as a repo-owned module through a `python -m` command array, and its module
docstring also documented that invocation shape. The execution-boundary contract requires repo-owned
module execution to go through canonical public surfaces or explicit repo-local executable files,
not ad-hoc module execution strings.

## What Changes

- Invoke the pydoclint compatibility runner by its repo-local file path from the package-owned
  pydoclint wrapper.
- Remove the stale `python -m` runner guidance string.
- Update wrapper tests to assert the file-path subprocess form.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=cli-framework-runtime-boundary; reuse=extend; change=the Cyclopts
  pilot pydoclint compatibility runner now respects repo-owned execution-boundary rules.

## Impact

- No new public command-plane command.
- No Cyclopts pilot scope change.
- The pydoclint compatibility process remains isolated from global Python startup.
