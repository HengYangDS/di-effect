## ADDED Requirements

### Requirement: Routing Signals Publish Residual Governance

Repository OpenSpec routing-signal artifacts MUST publish residual governance metadata that
distinguishes archived facet diagnostics, live capability adoption signals, and profile repair state
without changing route resolution behavior.

#### Scenario: routing JSON separates archived invalid facets

- GIVEN routing-signal evidence records invalid facet metadata from archived proposal history
- WHEN `di-effect repo openspec routing-signals` builds its JSON payload
- THEN the payload MUST include `residual_governance.archive_facet_metadata`
- AND that object MUST identify archived invalid facet count, active invalid facet count, handling,
  and the dynamic facet registry SSOT

#### Scenario: routing JSON separates no-history capabilities

- GIVEN live capability specs exist without scanned proposal history
- WHEN `di-effect repo openspec routing-signals` builds its JSON payload
- THEN the payload MUST include `residual_governance.live_capability_adoption`
- AND that object MUST list the no-history capability ids and classify them as adoption signals

#### Scenario: Markdown renders residual governance

- GIVEN routing-signal JSON contains residual governance metadata
- WHEN routing-signal Markdown is rendered
- THEN the Markdown MUST include a `Residual Governance` section
- AND the section MUST preserve routing, profile-repair, and unresolved-route counts as separate
  concepts
