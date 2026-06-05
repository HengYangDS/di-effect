## MODIFIED Requirements

### Requirement: Core Event Bus And Clock Runtime Capabilities

Terminal runtime paths that need event publication or time MUST depend on core injected runtime
capabilities instead of command-local, runner-local, policy-local, or provider-local time and event
dialects. The core capabilities MUST remain substrate contracts and MUST NOT become durable storage,
provider telemetry, evidence judgment, or Chronicle authority.

#### Scenario: OpenSpec routing projection CLIs supply generated time from the core clock boundary

- GIVEN the OpenSpec routing-signals and profile-repair plan CLIs build derived evidence artifacts
- WHEN they construct generated JSON payloads
- THEN they MUST obtain generated timestamps from a core `Clock` boundary
- AND they MUST preserve canonical UTC timestamp rendering for the payload fields
- AND routing snapshot, profile-repair planning, and rendering helpers MUST remain projection
  helpers rather than owning CLI runtime time
