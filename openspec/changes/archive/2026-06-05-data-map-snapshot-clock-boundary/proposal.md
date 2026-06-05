# Proposal: Data Map Snapshot Clock Boundary

---

## Why

The data-map snapshot builder already accepts an explicit `snapshot_time`, but the package-owned
generation runtime supplies that timestamp through a stdlib wall-clock helper. That leaves a
terminal runtime shell outside the core `Clock` boundary even though it is constructing a runtime
artifact timestamp.

This change keeps the artifact builder as a pure projection helper and moves the runtime time
decision to the command boundary through the existing core clock bridge.

## What Changes

In scope:

- Bind `di_effect_tooling.tools.data_map.generation.snapshot.main()` to the core `Clock` boundary
  when constructing the data-map snapshot timestamp.
- Preserve `build_data_map_snapshot(snapshot_time=...)` as the artifact projection contract.
- Add deterministic unit coverage proving the generated JSON payload uses an injected clock.

Out of scope:

- No change to `di_effect_data.artifacts.snapshots.data_map` default behavior.
- No new data-map runtime service, event bus, Chronicle writer, or provider abstraction.
- No broad migration of unrelated snapshot, monitoring, or generated-report timestamps.

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=data-map-snapshot-clock-boundary; reuse=extend; change=make the
  data-map snapshot generation runtime supply snapshot time from a core clock bridge;
  facet:lifecycle=authoring,validation,runtime; facet:surface=docs,schema;
  facet:authority=repo-local; facet:consumer=agent,human,hybrid

## Impact

- Affected code:

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/tools/data_map/generation/snapshot.py
  tests/unit/di_effect_tooling/tools/data_map/generation/test_io_surfaces.py
  openspec/specs/runtime-readiness/spec.md
  ```

- Interfaces, migrations, or operational risks:

  - `snapshot.main()` gains a keyword-only `clock` injection point for deterministic tests.
  - Normal command execution uses the existing core `system_clock()` bridge.
  - Data-map artifact builder semantics stay unchanged.
