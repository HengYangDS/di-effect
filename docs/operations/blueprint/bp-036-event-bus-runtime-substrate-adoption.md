---
Status: active
Date: 2026-06-08
---

# Event Bus Runtime Substrate Adoption

- **Status**: Active
- **Last Updated**: 2026-06-08
- **Reference map**: [Blueprint Index](README.md)
- **Terminal authority**:
  [BP-035 Terminal Architecture Canonical
  Blueprint](bp-035-terminal-architecture-canonical-blueprint.md)

## Purpose

This blueprint defines how the repository adopts the core `EventBus` as a runtime substrate across
governance, tooling, agents, and capability packages without turning it into a broker, log sink,
telemetry vendor, or Chronicle writer.

The ruling is:

```text
EventBus is the injected in-process semantic event boundary.
Adapters, streams, logs, telemetry, lineage, evidence, and Chronicle are downstream projections.
```

---

## Current Fact Boundary

Current `dev` has a real substrate, not only a prose target.

| Surface                 | Current fact                                                                   |
| ----------------------- | ------------------------------------------------------------------------------ |
| core protocol           | `di_effect_core.events.bus.protocol.EventBus` publishes `EventEnvelope`        |
| default no-op handler   | `NoopEventBus` accepts canonical envelopes without transport side effects      |
| hook bridge             | `HookEventBus` forwards canonical envelopes to `HookManager.emit_event`        |
| clock boundary          | `Clock`, `SystemClock`, and `FrozenClock` exist under `di_effect_core.runtime` |
| governance planning     | `GovernanceEffectEnv` injects `event_bus` and `clock`                          |
| deterministic proof     | governance planning tests assert event order and frozen timestamps             |
| failure channel         | event publication failures return typed `GovernanceError` in `Result.failure`  |
| stream descriptor shape | `EventStreamDescriptor` defines pollable stream projection metadata            |

Current `dev` does not yet have a global durable event broker, whole-repo EventBus adoption, full
OpenTelemetry or OpenLineage projection from the bus, Chronicle ingestion from the bus, or a
complete migration of command-local event/log/time dialects.

---

## Substrate Contract

Every terminal runtime path that emits semantic runtime events must use this chain:

```text
semantic stage
  -> EventEnvelope
  -> injected EventBus.publish(...)
  -> Result
  -> optional projection adapter
  -> evidence or Chronicle candidate
```

This is intentionally smaller than an event platform. The core bus owns only the semantic publish
boundary and failure channel. It must not own queue durability, retention, retry policy, telemetry
export, lineage payload schemas, evidence judgment, or Chronicle truth.

---

## Adoption Rules

1. A surface that already runs as a DI-Effect program must receive `EventBus` and `Clock` through
   its effect environment.
1. A surface that is still a parser shell or direct command must either lower into an effect
   environment or document a bridge over `EventEnvelope` and core clock.
1. Provider events, SDK logs, hosted agent events, JSONL rows, and telemetry spans may be evidence
   inputs, but they are not semantic authority until projected through repo-owned envelopes and
   judged evidence.
1. Runtime adapters may subscribe, forward, persist, or project events, but they cannot decide
   subject meaning, transition validity, proof closure, or Chronicle acceptance.
1. Event publication errors stay in `Result.failure`; they are not hidden in logs, prints, or
   provider exceptions.
1. A migration must name its subject owner, event names, payload contract, clock source, transport
   adapter when present, proof closure, and deletion target for the old local event dialect.
1. No package may introduce a second event bus abstraction as a caller-preservation wrapper.

---

## Projection Roles

| Projection        | Role below EventBus                                       | Forbidden ownership                               |
| ----------------- | --------------------------------------------------------- | ------------------------------------------------- |
| hook plugins      | in-process observer and extension bridge                  | semantic decision authority                       |
| JSONL streams     | bounded local fact or evidence stream                     | unbounded prompt context or Chronicle replacement |
| OpenTelemetry     | telemetry transport and operations projection             | runtime truth or evidence judgment                |
| OpenLineage       | lineage transport for data/capability events              | dataset, feature, or transition authority         |
| MCP event streams | agent-facing pollable projection                          | hidden agent memory or task authority             |
| evidence bundles  | replayable witness refs                                   | raw event sink without judging                    |
| Chronicle         | accepted judged facts                                     | raw event log or provider stream passthrough      |
| durable brokers   | transport for selected high-volume or cross-process paths | repo semantic owner                               |

---

## Migration Order

The adoption order is subject-gated, not framework-gated.

| Slice                   | Required closeout proof                                            |
| ----------------------- | ------------------------------------------------------------------ |
| governance planning     | already proven through injected events and deterministic clocks    |
| governance runtime      | event emission around runtime outcome and adapter projection       |
| command-plane leaves    | parser shells delegate semantic events to effect runtimes          |
| proof runners           | proof start, result, skip, and failure events use core envelopes   |
| agent surfaces          | MCP, capsule, and workcell streams project from bounded envelopes  |
| data/capability rail    | pipeline, lineage, quality, and publication events lower to core   |
| durable transport pilot | selected transport adapter proves replay and deletion of local log |

A slice cannot promote a transport until it proves that the old local log, ad hoc event payload, or
provider-native callback no longer owns semantic state.

---

## Non-Claims

This blueprint does not claim:

1. a repository-wide event broker exists;
1. all runtime paths already publish through `EventBus`;
1. OpenTelemetry, OpenLineage, MCP, or Chronicle consume every core event on this `dev` line;
1. JSONL evidence streams are eliminated; or
1. EventBus replaces evidence or Chronicle judgment.

It only fixes the adoption rule: terminal runtime semantics publish canonical event envelopes
through injected core capability before projection.
