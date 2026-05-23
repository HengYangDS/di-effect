# Harden Root-Relative Policy Cache Test Contract

## Summary

Align policy cache CLI tests with the checkout-neutral hosted policy cache contract by asserting
repository-root-relative cache keys where the CLI supplies the repository root.

## Why

Hosted Python portability jobs caught two legacy test expectations that still computed cache keys
without the repository root. Production now passes the root to persistent repo-owned cache surfaces,
so those tests asserted the retired absolute-path-sensitive behavior instead of the live contract.

## What Changes

- Clarify that hosted policy cache neutrality covers persisted cache keys as well as cache-hit
  predicates.
- Update focused CLI tests for import-boundary and module-dependency policy caches to expect
  root-relative cache keys.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-policy-cache-checkout-neutrality; reuse=extend;
  change=checkout-neutral hosted policy cache proof covers persisted cache keys and their focused
  CLI test expectations, not only fingerprint predicates; facet:lifecycle=validation;
  facet:surface=cli,schema

## Impact

- The tests now guard the same cache identity that hosted policy preflight uses.
- No runtime cache semantics change beyond preserving the root-relative contract already shipped.
