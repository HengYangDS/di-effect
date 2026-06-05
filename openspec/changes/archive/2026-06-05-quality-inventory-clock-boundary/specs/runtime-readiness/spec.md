## MODIFIED Requirements

### Requirement: Core Event Bus And Clock Runtime Capabilities

Terminal runtime paths that need event publication or time MUST depend on core injected runtime
capabilities instead of command-local, runner-local, policy-local, or provider-local time and event
dialects. The core capabilities MUST remain substrate contracts and MUST NOT become durable storage,
provider telemetry, evidence judgment, or Chronicle authority.

#### Scenario: quality-tool inventory generation supplies generated time from the core clock boundary

- GIVEN quality-tool inventory generation builds derived JSON and Markdown artifacts
- WHEN it constructs the inventory payload
- THEN it MUST obtain the generated timestamp from a core `Clock` boundary
- AND it MUST pass that timestamp through the payload builder's explicit `generated_at_utc` input
- AND inventory collection, rendering, fingerprint caching, and artifact comparison MUST remain
  projection helpers rather than owning CLI runtime time
