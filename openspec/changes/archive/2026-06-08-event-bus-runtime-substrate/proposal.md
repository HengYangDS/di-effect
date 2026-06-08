# Proposal: Event Bus Runtime Substrate

---

## Why

The repository now has core `EventBus` and `Clock` contracts plus a governance planning proof, but
the whole repository still needs an adoption contract that prevents command-local, runner-local,
adapter-local, provider-local, JSONL-local, or telemetry-local event dialects from becoming parallel
semantic authorities.

This phase should not add a broker or a telemetry stack. The useful move is to make the existing
core bus the required substrate boundary for terminal runtime semantics and to define how
projections remain downstream.

---

## What Changes

In scope:

- Add BP-036 as the EventBus substrate adoption blueprint.
- Register BP-036 in the active blueprint authority chain.
- Extend `runtime-readiness` with adoption requirements for event-envelope ownership, projection
  boundaries, and subject-gated migration.

Out of scope:

- No durable broker.
- No OpenTelemetry, OpenLineage, MCP stream, evidence writer, or Chronicle writer implementation.
- No whole-repo event migration.
- No package topology move.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=event-bus-runtime-substrate; reuse=extend; change=add EventBus
  adoption contract and projection boundary; facet:lifecycle=authoring,validation,runtime;
  facet:surface=docs,schema; facet:authority=repo-local; facet:consumer=agent,human,hybrid

---

## Impact

- Affected docs:

  ```text
  docs/operations/blueprint/README.md
  docs/operations/blueprint/bp-036-event-bus-runtime-substrate-adoption.md
  ```

- Affected specs:

  ```text
  openspec/specs/runtime-readiness/spec.md
  ```

- Operational risk:

  - Low. This is an authority and readiness-spec change only.
  - The main risk is overclaiming active event transport support, so the blueprint and spec state
    the non-claims explicitly.
