# Design: Event Bus Runtime Substrate

---

## Context

Current `dev` includes the useful EventBus primitives:

1. `EventBus` protocol in `di-effect-core`;
1. `NoopEventBus` as the default no-transport handler;
1. `HookEventBus` as an in-process hook bridge;
1. canonical `EventEnvelope`;
1. `EventStreamDescriptor` for pollable stream projections;
1. `Clock`, `SystemClock`, and `FrozenClock`; and
1. governance planning effects that inject `event_bus` and `clock`.

That is enough substrate to set adoption rules. It is not enough to claim repository-wide event
transport, durable replay, telemetry export, lineage export, evidence writing, or Chronicle
ingestion.

---

## Decision

Add BP-036 and a `runtime-readiness` spec delta that define EventBus as the injected in-process
semantic event boundary.

The event chain is:

```text
semantic stage
  -> EventEnvelope
  -> injected EventBus.publish(...)
  -> Result
  -> optional projection adapter
  -> evidence or Chronicle candidate
```

Projection systems stay below this chain:

1. hooks observe in process;
1. JSONL streams remain bounded local streams;
1. OpenTelemetry remains operations telemetry;
1. OpenLineage remains lineage transport;
1. MCP streams remain agent-facing projections;
1. evidence bundles remain replayable witness refs; and
1. Chronicle remains judged fact memory.

---

## Boundaries

This change does not implement a transport. It codifies adoption rules and makes follow-up
migrations subject-gated.

EventBus owns the semantic publish boundary and failure channel only. It does not own queue
durability, retention, retry policy, telemetry export, lineage payload schemas, evidence judgment,
or Chronicle truth.

---

## Alternatives Considered

### Add A Durable Broker Now

Rejected. A broker would add transport complexity before the repository has a subject-gated event
taxonomy and deletion tests for existing local event dialects.

### Treat JSONL Streams As The Bus

Rejected. JSONL streams are useful bounded evidence or fact streams, but they are storage/projection
artifacts. They should not own semantic event publication.

### Let Each Runtime Surface Choose Its Own Event API

Rejected. That preserves local dialects and prevents whole-repo DI-Effect convergence.
