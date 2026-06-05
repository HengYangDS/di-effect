# Proposal: Core Event Bus Clock Runtime

---

## Why

The whole-repo DI-Effect grammar now requires terminal runtime paths to use injected clock and event
services before evidence and Chronicle projection. The repository already has event envelopes,
hooks, `Result`, and governance `Effect` planning, but it still lacks a first-class core `Clock` and
`EventBus` contract. As a result, governance planning can be expressed as an `Effect` while still
depending on implicit time and missing lifecycle event publication.

## What Changes

In scope:

- Add minimal `di_effect_core.runtime.clock` contracts and local implementations.
- Add minimal `di_effect_core.events.bus` contracts and a hook bridge over the existing
  `HookManager`.
- Route default event envelope timestamps through the core clock bridge.
- Extend governance `Effect` environments with injected `event_bus` and `clock` capabilities.
- Publish deterministic governance planning lifecycle events through the injected event bus.
- Add focused tests proving deterministic timestamps, event ordering, hook bridging, and event
  publish failures represented as `Result.failure`.

Out of scope:

- No durable event broker, JSONL sink, OpenTelemetry, OpenLineage, MCP stream, or Chronicle writer.
- No bulk migration of all raw time usage across the repository.
- No package topology move.
- No claim that every terminal surface already satisfies the new runtime grammar.

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=core-event-bus-clock-runtime; reuse=extend; change=add core Clock and
  EventBus contracts and prove governance planning uses injected event/time capabilities;
  facet:lifecycle=authoring,validation,runtime; facet:surface=docs,schema;
  facet:authority=repo-local; facet:consumer=agent,human,hybrid

## Impact

- Affected code:

  ```text
  packages/di-effect-core/src/di_effect_core/runtime/clock/protocol.py
  packages/di-effect-core/src/di_effect_core/runtime/clock/system.py
  packages/di-effect-core/src/di_effect_core/runtime/clock/frozen.py
  packages/di-effect-core/src/di_effect_core/events/bus/protocol.py
  packages/di-effect-core/src/di_effect_core/events/bus/noop.py
  packages/di-effect-core/src/di_effect_core/events/bus/hooks.py
  packages/di-effect-core/src/di_effect_core/events/envelope.py
  packages/di-effect-governance/src/di_effect_governance/kernel/effects.py
  tests/unit/di_effect_core/test_clock.py
  tests/unit/di_effect_core/test_event_bus.py
  tests/unit/di_effect_governance/test_kernel_effects.py
  ```

- Interfaces, migrations, or operational risks:

  - `GovernanceEffectEnv` gains defaulted capabilities, preserving existing construction sites while
    making the new runtime services explicit.
  - Event bus publication failures now fail the governance effect at the publishing stage. The
    default `NoopEventBus` preserves existing behavior unless callers inject a stricter bus.
