## MODIFIED Requirements

### Requirement: Core Event Bus And Clock Runtime Capabilities

Terminal runtime paths that need event publication or time MUST depend on core injected runtime
capabilities instead of command-local, runner-local, policy-local, or provider-local time and event
dialects. The core capabilities MUST remain substrate contracts and MUST NOT become durable storage,
provider telemetry, evidence judgment, or Chronicle authority.

#### Scenario: compliance-diff report generation supplies generated time from the core clock boundary

- GIVEN compliance-diff generation builds a derived JSON governance report
- WHEN it constructs the diff report payload
- THEN it MUST obtain the generated timestamp from a core `Clock` boundary
- AND it MUST pass that timestamp through the report builder's explicit `generated_at` input
- AND compliance report loading, diff calculation, check-mode timestamp preservation, and artifact
  writing MUST remain projection helpers rather than owning command runtime time
