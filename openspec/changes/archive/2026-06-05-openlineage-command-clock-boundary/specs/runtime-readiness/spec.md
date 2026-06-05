## MODIFIED Requirements

### Requirement: Core Event Bus And Clock Runtime Capabilities

Terminal runtime paths that need event publication or time MUST depend on core injected runtime
capabilities instead of command-local, runner-local, policy-local, or provider-local time and event
dialects. The core capabilities MUST remain substrate contracts and MUST NOT become durable storage,
provider telemetry, evidence judgment, or Chronicle authority.

#### Scenario: OpenLineage command supplies event time from the core clock boundary

- GIVEN `di-effect tools lineage emit-openlineage` builds a sample OpenLineage event
- WHEN the command constructs the event payload
- THEN it MUST obtain the event timestamp from a core `Clock` boundary
- AND it MUST pass that timestamp through the OpenLineage adapter's explicit `event_time` input
- AND the OpenLineage adapter MUST remain a provider payload projection rather than owning command
  runtime time
