## MODIFIED Requirements

### Requirement: Core Event Bus And Clock Runtime Capabilities

Terminal runtime paths that need event publication or time MUST depend on core injected runtime
capabilities instead of command-local, runner-local, policy-local, or provider-local time and event
dialects. The core capabilities MUST remain substrate contracts and MUST NOT become durable storage,
provider telemetry, evidence judgment, or Chronicle authority.

#### Scenario: control-plane audit CLI supplies generated time from the core clock boundary

- GIVEN the OpenSpec control-plane audit CLI builds generated evidence artifacts
- WHEN it constructs the audit payload
- THEN it MUST obtain the generated timestamp from a core `Clock` boundary
- AND it MUST pass that timestamp through the audit report builder's explicit `generated_at` input
- AND the audit report builder MUST remain a projection helper rather than owning CLI runtime time
