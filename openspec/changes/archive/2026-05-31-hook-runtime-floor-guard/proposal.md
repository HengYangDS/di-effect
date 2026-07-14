# Proposal: hook-runtime-floor-guard

## Summary

Make tracked Git hook entrypoints fail closed or re-exec into the canonical Python 3.12 host runtime
before importing repo Python modules.

## Problem

`git commit` and `git worktree add` can invoke `.githooks/*` through whatever `python` appears first
on the caller's `PATH`. When that interpreter is older than the repository runtime floor, the hook
can fail while importing bootstrap modules such as `_hook.repo.loading` instead of reporting the
governed Python 3.12 runtime requirement. The result is a late, low-quality failure at the exact
stage that should provide the clearest guardrail.

## Scope

- Add a hook-local interpreter guard that runs before importing repo hook modules.
- Prefer the canonical pixi host env in the active worktree or the primary `dev` worktree.
- Keep hosted and Docker runtime behavior governed by existing CI/runtime policy.
- Add regression tests for entrypoint ordering, re-exec behavior, and clear failure output.
- Update the proof-lane execution spec to make this pre-import guard part of the hook contract.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=git-hook-runtime-floor-bootstrap; reuse=extend; change=tracked Git
  hook entrypoints guard the Python 3.12 runtime floor before importing repo Python modules.

## Non-Goals

- Adding a second public hook command surface.
- Reintroducing pre-floor Python or broad old-Python compatibility.
- Changing branch publication policy or pre-push proof depth semantics.
