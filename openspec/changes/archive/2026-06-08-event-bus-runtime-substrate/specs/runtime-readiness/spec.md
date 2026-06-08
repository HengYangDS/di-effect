# Delta for runtime-readiness

---

## ADDED Requirements

### Requirement: EventBus Adoption Is Subject-Gated

Terminal runtime event adoption MUST start from the core `EventBus` and `EventEnvelope` substrate
before selecting a transport, log sink, telemetry exporter, lineage exporter, MCP stream, evidence
writer, or Chronicle projection. EventBus adoption MUST be subject-gated and MUST delete or demote
the local event dialect it replaces.

#### Scenario: event semantics publish before projection

- GIVEN a runtime surface emits a semantic lifecycle event for governance, proof, agent, tooling, or
  capability execution
- WHEN maintainers migrate that surface toward terminal style
- THEN the semantic stage MUST build a canonical `EventEnvelope` and publish it through an injected
  `EventBus` or documented bridge
- AND JSONL rows, OpenTelemetry spans, OpenLineage events, MCP stream rows, evidence bundles, and
  Chronicle candidates MUST remain downstream projections or judged outputs

#### Scenario: projection adapters do not become parallel event authorities

- GIVEN a hook plugin, telemetry exporter, lineage exporter, MCP event stream, durable broker, JSONL
  writer, evidence writer, or Chronicle writer consumes runtime events
- WHEN the adapter is introduced or migrated
- THEN it MUST consume canonical event envelopes or an explicitly documented lowering from those
  envelopes
- AND it MUST NOT define a second event-bus abstraction, own subject meaning, decide transition
  validity, decide proof closure, or promote raw provider events into Chronicle truth

#### Scenario: migration names the old dialect deletion target

- GIVEN a command, runner, policy gate, adapter, capability package, or agent-facing surface has a
  local event, logging, timing, JSONL, callback, or provider-stream dialect
- WHEN maintainers migrate it to the EventBus substrate
- THEN the change MUST name the subject owner, event names, payload contract, clock source,
  projection adapter if present, proof closure, and deletion target for the old dialect
- AND broad mechanical rewrites without a deletion target MUST NOT count as EventBus adoption
