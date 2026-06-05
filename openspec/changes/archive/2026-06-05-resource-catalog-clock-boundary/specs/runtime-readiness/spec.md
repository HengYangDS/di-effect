## MODIFIED Requirements

### Requirement: Core Event Bus And Clock Runtime Capabilities

Terminal runtime paths that need event publication or time MUST depend on core injected runtime
capabilities instead of command-local, runner-local, policy-local, or provider-local time and event
dialects. The core capabilities MUST remain substrate contracts and MUST NOT become durable storage,
provider telemetry, evidence judgment, or Chronicle authority.

#### Scenario: resource catalog generation supplies generated time from the core clock boundary

- GIVEN resource catalog generation builds registry and lock artifacts from resource pack entries
- WHEN it constructs registry and lock payloads
- THEN it MUST obtain default generated timestamps from a core `Clock` boundary
- AND it MUST pass those timestamps through the registry and lock builders' explicit `generated_at`
  inputs
- AND check mode MUST continue to preserve existing artifact timestamps rather than forcing a fresh
  runtime timestamp
