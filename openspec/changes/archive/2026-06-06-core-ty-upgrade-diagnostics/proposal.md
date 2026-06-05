# Proposal: Core Ty Upgrade Diagnostics

---

## Why

The upgraded `ty` proof lane now checks `di-effect-core` more strictly. Core computation dependency
validation and injector global-cache storage need explicit runtime type guards and cache generic
parameters so the proof lane can verify the current behavior without suppressions.

---

## What Changes

In scope:

- Make primitive dependency target metadata access depend on an explicit runtime `type` guard.
- Declare the global injector TTL cache key, value, and timer parameter types.
- Preserve current dependency validation and cache behavior.

Out of scope:

- Changing dependency marker semantics.
- Changing cache eviction, key identity, or missing-sentinel behavior.
- Adding type-checker suppressions, compatibility wrappers, or alias surfaces.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-baseline`: subject=core-ty-upgrade-diagnostics; reuse=extend; change=Require core runtime
  helpers targeted by the active ty proof lane to express narrowing and cache generic parameters
  directly without suppressions; facet:lifecycle=validation; facet:surface=cli;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `packages/di-effect-core/src/di_effect_core/computation/core.py`
  - `packages/di-effect-core/src/di_effect_core/injector/global_cache.py`
  - `di-effect repo check quality ty packages/di-effect-core`

- Interfaces, migrations, or operational risks:

  - No public API or runtime behavior changes.
