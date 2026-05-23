# Harden Strict Audit Cache Fingerprints

## Summary

Make strict-audit cache fingerprints stable across linked worktrees by using repo-relative content
tokens for repo-owned inputs while keeping external tool tokens tied to the active host environment.

## Why

- Strict-audit cache paths are shared from task worktrees back to the primary checkout.
- The full strict-audit fingerprint still used absolute path and mtime tokens for configs and
  governed source files.
- That made a task-worktree validation cache unusable from the primary checkout even when content,
  HEAD, and runtime state were identical.

## What Changes

- Replace repo-owned strict-audit stat tokens with repo-relative content tokens.
- Reuse one content-token helper for environment files, strict-audit configs, runtime state, and
  governed scope files.
- Add regression tests for worktree-neutral, mtime-neutral fingerprints and content-change
  invalidation.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=strict-audit-cache-portability; reuse=extend; change=strict-audit cache
  fingerprints for repo-owned inputs are content-based and worktree-neutral while still changing
  when governed content changes; facet:lifecycle=validation; facet:surface=cli

## Impact

- Hot strict-audit cache entries created in a linked task worktree can be reused by the primary
  checkout when governed content and runtime inputs are unchanged.
- Host tool changes still invalidate strict-audit cache entries through external tool tokens.
