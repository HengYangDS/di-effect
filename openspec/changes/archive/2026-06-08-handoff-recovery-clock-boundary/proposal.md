# Proposal: Handoff Recovery Clock Boundary

---

## Why

Handoff recovery reporting builds a derived control-plane contract artifact, but the contract
builder obtains `generated_at_utc` through a stdlib wall-clock helper. That lets projection code own
runtime time locally instead of receiving it from the core `Clock` boundary.

This change keeps handoff-batch discovery, document signal extraction, integrity payload shaping,
and artifact writing as projection logic. Runtime time acquisition moves to the CLI runtime
boundary, and the contract builder receives the generated timestamp explicitly.

## What Changes

In scope:

- Make `build_handoff_recovery_contract()` require explicit `generated_at_utc`.
- Bind `di_effect_tooling.repo.control_plane.reports.handoff_recovery._run()` to the core `Clock`
  boundary when constructing contract timestamps.
- Preserve canonical `Z` timestamp rendering through the shared UTC formatter.
- Add deterministic unit coverage proving the runtime passes an injected clock timestamp into the
  generated contract.

Out of scope:

- No change to handoff-batch discovery, document signal extraction, integrity checks, artifact
  writing, or runtime validation.
- No new handoff recovery runtime manager, event publisher, or timestamp helper layer.
- No broad migration of unrelated evidence, Chronicle, telemetry, lock, cache, or duration
  timestamps.

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=handoff-recovery-clock-boundary; reuse=extend; change=make handoff
  recovery contract generation supply generated time from a core clock bridge;
  facet:lifecycle=authoring,validation,runtime; facet:surface=docs,schema;
  facet:authority=repo-local; facet:consumer=agent,human,hybrid

## Impact

- Affected code:

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/reports/handoff_recovery.py
  tests/unit/di_effect_tooling/repo/control_plane/reports/test_handoff_recovery.py
  openspec/specs/runtime-readiness/spec.md
  ```

- Interfaces, migrations, or operational risks:

  - `_run()` gains a keyword-only `clock` injection point for deterministic tests.
  - `build_handoff_recovery_contract()` gains an explicit `generated_at_utc` input.
  - Normal command execution uses the existing core `system_clock()` bridge.
