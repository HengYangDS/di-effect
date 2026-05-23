# Harden Policy Cache Repo Root Authority

## Summary

Make relative policy cache paths resolve against the declared repository root when
`DI_EFFECT_REPO_ROOT` is present and owns the caller root, so hosted CI cache readers and cache
surface diagnostics share one root authority.

## Why

- Hosted CI showed repo-owned cache files in `var/cache`, but preflight diagnostics still reported
  `file_unavailable` for relative cache paths.
- The previous path fix made relative paths root-relative, but it still trusted the caller-provided
  root even when CI had already declared `DI_EFFECT_REPO_ROOT`.
- Cache path resolution needs one SSOT root authority across wrapper bootstrap, surface diagnostics,
  and policy preflight.

## What Changes

- Add a cache base-root resolver that uses `DI_EFFECT_REPO_ROOT` before the caller root when the
  caller root belongs to that declared repository tree.
- Resolve explicit relative cache paths and default relative cache paths against that cache base
  root.
- Display preflight cache diagnostic paths relative to the same base root.
- Cover the hosted-CI shape where policy preflight receives a package-level root while the cache
  files live under the declared repo root.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=policy-cache-repo-root-authority; reuse=extend; change=policy
  cache path resolution uses the declared repository root as the cache root authority when present;
  facet:lifecycle=validation; facet:surface=cli

## Impact

- Hosted CI cache diagnostics, preflight cache loading, and default cache paths use the same
  relative root.
- Local callers without `DI_EFFECT_REPO_ROOT` keep caller-root semantics.
