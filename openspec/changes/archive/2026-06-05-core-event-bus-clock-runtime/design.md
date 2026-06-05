# Design: Core Event Bus Clock Runtime

---

## Boundary

This change introduces the smallest substrate needed by the terminal DI-Effect grammar:

```text
EffectProgram -> injected handler environment -> Result -> EventBus
```

The new core contracts are runtime capabilities. They do not own governance meaning, evidence
judgment, Chronicle truth, durable storage, or provider telemetry payloads.

## Clock

`di_effect_core.runtime.clock.protocol.Clock` is a protocol with three operations:

- `timestamp()` for event envelopes and wall-clock runtime facts;
- `monotonic()` for elapsed-time measurement; and
- `utc_now()` for typed UTC datetime consumers.

`SystemClock` is the process-boundary bridge over Python runtime time. `FrozenClock` is the
deterministic proof and replay implementation. Existing `build_event()` defaults to the system clock
bridge so the raw time dependency has one core owner.

## Event Bus

`di_effect_core.events.bus.protocol.EventBus` publishes canonical `EventEnvelope` values and returns
`Result[Exception, EventEnvelope]`. Core includes:

- `NoopEventBus` for semantic paths that do not yet have an active transport; and
- `HookEventBus` as the bridge to the existing `HookManager`.

Durable streams, MCP bridges, OpenTelemetry, OpenLineage, JSONL evidence, and Chronicle writers
remain future adapters over this contract.

## Governance Integration

`GovernanceEffectEnv` now carries `event_bus` and `clock` defaults. The planning effect publishes
stage events after each successful semantic step:

1. `governance.subjects.resolved`
1. `governance.reuse.decided`
1. `governance.proofs.selected`
1. `governance.plan.built`
1. `governance.plan.validated`

The event payloads use stable governance identifiers and selected planning facts. Publication is
part of the `Effect` result chain: if an injected bus rejects an event or does not return `Result`,
planning returns a typed `GovernanceError`. The hook bridge remains no-raise in practice because
`HookManager` isolates plugin failures.

## Alternatives

- Put event publishing directly in `HookManager`. Rejected because hooks are one transport, not the
  runtime bus contract.
- Add a durable event store now. Rejected because storage, streaming, and Chronicle projection need
  separate adapter and evidence semantics.
- Leave event publication best-effort in governance. Rejected because an injected runtime capability
  that returns `Result` should be visible in the effect chain when it fails.
