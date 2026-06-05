# Delta for runtime-readiness

---

## ADDED Requirements

### Requirement: Core Event Bus And Clock Runtime Capabilities

Terminal runtime paths that need event publication or time MUST depend on core injected runtime
capabilities instead of command-local, runner-local, policy-local, or provider-local time and event
dialects. The core capabilities MUST remain substrate contracts and MUST NOT become durable storage,
provider telemetry, evidence judgment, or Chronicle authority.

#### Scenario: core owns minimal event and clock substrate

- GIVEN maintainers need a runtime path to publish lifecycle events or obtain runtime time
- WHEN the path is implemented as a DI-Effect effect environment
- THEN the environment MUST receive a core `Clock` and `EventBus` capability or a documented bridge
  over those contracts
- AND hook, telemetry, lineage, stream, evidence, and Chronicle adapters MUST remain transports or
  projections over canonical event envelopes rather than parallel event authorities

#### Scenario: governance planning emits lifecycle events through injected capabilities

- GIVEN governance planning resolves subjects, decides reuse, selects proofs, builds a transition
  plan, and validates the plan
- WHEN `plan_governance_transition()` runs with an injected event bus and deterministic clock
- THEN each successful stage MUST publish a canonical event envelope with the injected timestamp and
  governance context
- AND the event order MUST follow the semantic planning order from subject resolution through plan
  validation

#### Scenario: event publication failure stays in the Result channel

- GIVEN a governance runtime path injects an event bus that rejects publication or returns a
  non-`Result` value
- WHEN a lifecycle event is published
- THEN the governance effect MUST return a typed `GovernanceError` in `Result.failure`
- AND the failure MUST include the event name and failed stage rather than being hidden in an ad hoc
  log line or provider-specific exception path
