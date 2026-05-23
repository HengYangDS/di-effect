# Harden Policy Cache Path Root Resolution

## Summary

Make policy preflight and shared runtime cache path resolution interpret relative cache-path
overrides against the repository root, not the process working directory.

## Why

- Hosted policy cache diagnostics showed repo-owned cache files under `var/cache/...`, but preflight
  cache loading still reported `file_unavailable` for the same relative paths.
- The root cause was split cache-path semantics: command-context paths were repo-root relative,
  while env-driven preflight paths and the shared runtime resolver used the current process
  directory.
- That split violated SSOT and made hosted CI cache reuse depend on runner cwd rather than the
  declared repo root.

## What Changes

- Add one shared cache-path value resolver that treats explicit relative cache paths as repo-root
  relative and preserves absolute or home-expanded paths.
- Reuse that resolver from the shared runtime cache resolver and policy preflight cache bindings.
- Add focused tests that simulate hosted CI with cwd outside the repo root and verify standard cache
  diagnostics report `load_reason=ok`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=policy-cache-path-root-resolution; reuse=extend; change=policy
  cache path overrides resolve relative to the repository root across preflight and shared runtime
  cache surfaces; facet:lifecycle=validation; facet:surface=cli

## Impact

- Hosted CI can consume restored repo-owned policy cache files even when job subprocess cwd differs
  from the checkout root.
- Existing absolute cache paths and default cache paths keep their behavior.
