# Proposal: Resource Catalog Clock Boundary

---

## Why

Resource catalog generation already builds registry and lock artifacts through helpers that require
explicit `generated_at` values. The orchestration function still obtains that timestamp through a
stdlib wall-clock helper, leaving a package-owned artifact generation shell outside the core `Clock`
boundary.

This change keeps resource payload builders as pure artifact projections and moves runtime time
acquisition to the generation boundary through the existing core clock bridge.

## What Changes

In scope:

- Bind `di_effect_tooling.repo.resource.catalog.generation.control.run_registry()` to the core
  `Clock` boundary when constructing registry and lock timestamps.
- Preserve the existing check-mode behavior that reuses timestamps already present in generated
  artifacts.
- Preserve canonical `Z` timestamp rendering through the shared UTC formatter.
- Add deterministic unit coverage proving registry and lock payload builders receive timestamps from
  an injected clock.

Out of scope:

- No change to pack loading, entry collection, registry validation, or artifact rendering.
- No new resource catalog runtime manager, event publisher, or timestamp helper layer.
- No broad migration of unrelated resource or compliance report timestamps.

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=resource-catalog-clock-boundary; reuse=extend; change=make resource
  catalog generation supply registry and lock generated time from a core clock bridge;
  facet:lifecycle=authoring,validation,runtime; facet:surface=docs,schema;
  facet:authority=repo-local; facet:consumer=agent,human,hybrid

## Impact

- Affected code:

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/resource/catalog/generation/control.py
  tests/unit/di_effect_tooling/repo/resource/test_generation.py
  openspec/specs/runtime-readiness/spec.md
  ```

- Interfaces, migrations, or operational risks:

  - `run_registry()` gains a keyword-only `clock` injection point for deterministic tests.
  - Normal execution uses the existing core `system_clock()` bridge.
  - Registry and lock payload builder contracts stay unchanged.
