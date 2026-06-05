# Proposal: Quality Inventory Clock Boundary

---

## Why

Quality-tool inventory generation builds derived JSON and Markdown artifacts, but its payload
builder still obtains `generated_at_utc` through a stdlib wall-clock helper. That makes a generated
quality/governance projection own runtime time locally instead of receiving it from the core `Clock`
boundary.

This change keeps inventory collection and rendering as projection logic, makes the payload builder
accept an explicit timestamp, and moves runtime time acquisition to the CLI boundary.

## What Changes

In scope:

- Make `build_quality_tool_inventory_payload()` require explicit `generated_at_utc`.
- Bind `di_effect_tooling.repo.quality_tool_inventory.cli.generate._run()` to the core `Clock`
  boundary when constructing quality inventory payload timestamps.
- Preserve canonical `Z` timestamp rendering through the shared UTC formatter.
- Add deterministic unit coverage proving the CLI passes an injected clock timestamp into the
  payload builder.

Out of scope:

- No change to inventory collection, fingerprint caching, Markdown rendering, artifact comparison,
  or side-artifact normalization.
- No new quality inventory runtime manager, event publisher, or timestamp helper layer.
- No broad migration of unrelated compliance, Chronicle, telemetry, or lock timestamps.

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=quality-inventory-clock-boundary; reuse=extend; change=make
  quality-tool inventory generation supply generated time from a core clock bridge;
  facet:lifecycle=authoring,validation,runtime; facet:surface=docs,schema;
  facet:authority=repo-local; facet:consumer=agent,human,hybrid

## Impact

- Affected code:

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory/cli/generate.py
  packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory/runtime/artifacts.py
  tests/unit/di_effect_tooling/repo/quality_tool_inventory/test_generate.py
  openspec/specs/runtime-readiness/spec.md
  ```

- Interfaces, migrations, or operational risks:

  - `_run()` gains a keyword-only `clock` injection point for deterministic tests.
  - `build_quality_tool_inventory_payload()` gains an explicit `generated_at_utc` input.
  - Normal command execution uses the existing core `system_clock()` bridge.
