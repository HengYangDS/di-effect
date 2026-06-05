# Proposal: Routing Clock Boundary

---

## Why

OpenSpec routing-signal and profile-repair plan CLIs generate derived evidence artifacts, but their
`generated_at` payload fields still come from a stdlib wall-clock helper. That leaves two terminal
reporting shells outside the core `Clock` boundary even though the rest of the routing snapshot,
planning, and rendering code is already a derived projection surface.

This change keeps routing analysis helpers as projection logic and moves runtime time acquisition to
the CLI boundary through the existing core clock bridge.

## What Changes

In scope:

- Bind `di_effect_tooling.repo.openspec_spec.cli.routing.signals._run()` to the core `Clock`
  boundary when constructing the routing-signal report timestamp.
- Bind `di_effect_tooling.repo.openspec_spec.cli.routing.profile_repair_plan._run()` to the core
  `Clock` boundary when constructing the profile-repair plan timestamp.
- Preserve the existing canonical `Z` timestamp shape by formatting the injected clock value with a
  pure UTC formatter.
- Add deterministic unit coverage proving both generated JSON payloads use injected clocks.

Out of scope:

- No change to routing snapshot, profile-repair planning, or Markdown rendering semantics.
- No new OpenSpec runtime manager, event bus adapter, Chronicle writer, or report-time helper layer.
- No broad migration of unrelated report timestamps.

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=routing-clock-boundary; reuse=extend; change=make OpenSpec routing
  projection CLIs supply generated time from a core clock bridge;
  facet:lifecycle=authoring,validation,runtime; facet:surface=docs,schema;
  facet:authority=repo-local; facet:consumer=agent,human,hybrid

## Impact

- Affected code:

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/cli/routing/signals.py
  packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/cli/routing/profile_repair_plan.py
  tests/unit/di_effect_tooling/repo/openspec_spec/cli/test_openspec_commands_routing_signals_main_reexecs_output_overrides.py
  openspec/specs/runtime-readiness/spec.md
  ```

- Interfaces, migrations, or operational risks:

  - Both `_run()` functions gain a keyword-only `clock` injection point for deterministic tests.
  - Normal command execution uses the existing core `system_clock()` bridge.
  - Routing snapshot, profile-repair planner, and rendering helpers stay projection-only.
