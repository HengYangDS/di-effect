## MODIFIED Requirements

### Requirement: Core Event Bus And Clock Runtime Capabilities

Terminal runtime paths that need event publication or time MUST depend on core injected runtime
capabilities instead of command-local, runner-local, policy-local, or provider-local time and event
dialects. The core capabilities MUST remain substrate contracts and MUST NOT become durable storage,
provider telemetry, evidence judgment, or Chronicle authority.

#### Scenario: handoff recovery contract generation supplies generated time from the core clock boundary

- GIVEN handoff recovery reporting builds a derived control-plane contract artifact
- WHEN it constructs the recovery contract payload
- THEN it MUST obtain the generated timestamp from a core `Clock` boundary
- AND it MUST pass that timestamp through the contract builder's explicit `generated_at_utc` input
- AND handoff-batch discovery, document signal extraction, integrity payload shaping, artifact
  writing, and runtime validation MUST remain projection helpers rather than owning command runtime
  time
