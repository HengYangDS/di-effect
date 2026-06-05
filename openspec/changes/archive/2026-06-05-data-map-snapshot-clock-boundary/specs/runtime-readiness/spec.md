## MODIFIED Requirements

### Requirement: Core Event Bus And Clock Runtime Capabilities

Terminal runtime paths that need event publication or time MUST depend on core injected runtime
capabilities instead of command-local, runner-local, policy-local, or provider-local time and event
dialects. The core capabilities MUST remain substrate contracts and MUST NOT become durable storage,
provider telemetry, evidence judgment, or Chronicle authority.

#### Scenario: data-map snapshot generation supplies snapshot time from the core clock boundary

- GIVEN the package-owned data-map snapshot generation runtime builds a JSON snapshot artifact
- WHEN it constructs the snapshot payload
- THEN it MUST obtain the snapshot timestamp from a core `Clock` boundary
- AND it MUST pass that timestamp through the snapshot builder's explicit `snapshot_time` input
- AND the data-map snapshot builder MUST remain an artifact projection helper rather than owning
  command runtime time
