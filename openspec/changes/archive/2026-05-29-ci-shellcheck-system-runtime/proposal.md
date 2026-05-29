# Proposal: CI ShellCheck System Runtime

## Why

The hosted GitLab `precommit` job failed while pre-commit was building the `shellcheck_py` hook
environment. The failure was an upstream binary download `IncompleteRead`, not a ShellCheck finding
and not a Python runtime mismatch. Keeping that download hidden inside pre-commit environment
creation makes the CI gate nondeterministic and bypasses the repository retry helper.

## What Changes

- Replace the `shellcheck-py` pre-commit repository with a local system `shellcheck` hook.
- Add a CI ShellCheck installer that uses the hosted runner package manager with bounded retry.
- Install ShellCheck before hosted CI runs the precommit job.
- Keep ShellCheck enabled at the same severity.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=hosted-ci-precommit-tool-runtime; reuse=extend; change=hosted CI
  precommit must install ShellCheck through repository package bootstrap before running hooks
  instead of downloading ShellCheck from hook build isolation; facet:surface=cli;
  facet:lifecycle=validation

## Non-Goals

- No removal of ShellCheck coverage.
- No new package manager authority.
- No change to the Python support window.
