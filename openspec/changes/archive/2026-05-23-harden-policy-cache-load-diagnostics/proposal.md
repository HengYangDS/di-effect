# Harden Policy Cache Load Diagnostics

## Summary

Expose the standard cache payload load decision inside policy preflight cache diagnostics so a
restored-but-unused policy cache can be classified as unavailable, stale by schema version,
malformed, or merely fingerprint-stale.

## Why

- Hosted CI restored repo-owned policy cache files, and the surface summary showed non-empty
  entries.
- The preflight match diagnostic collapsed every empty loaded entry map into `key_missing`, which
  made cache path, schema, and version failures indistinguishable from a legitimate missing key.
- That ambiguity slowed CI cache optimization because the observable evidence did not identify which
  layer owned the miss.

## What Changes

- Add a standard cache-entry load result that preserves the existing `load_cache_entries` API while
  exposing the load reason and cache payload version for diagnostics.
- Include `load_reason`, `cache_version`, and `expected_version` in preflight match diagnostics.
- Cover the canonical agent-directives default root-relative cache path and standard cache
  version-mismatch diagnostics with focused tests.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=policy-cache-load-diagnostics; reuse=extend; change=preflight
  cache diagnostics expose standard cache payload load decisions without changing hit semantics;
  facet:lifecycle=validation; facet:surface=cli,schema

## Impact

- CI cache misses become attributable to payload load state, key state, or fingerprint state.
- Existing cache-hit behavior and cache file schema remain unchanged.
