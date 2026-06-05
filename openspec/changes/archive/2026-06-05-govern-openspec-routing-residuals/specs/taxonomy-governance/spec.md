## ADDED Requirements

### Requirement: Routing Residuals Stay Separate From Repair Authority

The repository OpenSpec taxonomy MUST distinguish residual routing governance from mutable
capability ownership, capability-local profile repair, and dynamic facet registry repair.

#### Scenario: archived invalid facets are frozen diagnostics

- GIVEN archived proposal metadata uses a facet axis or value outside the tracked dynamic facet
  registry
- WHEN maintainers review routing residuals
- THEN the archived proposal text MUST remain unchanged
- AND the residual MUST be treated as diagnostic evidence against the live facet registry rather
  than as profile repair pressure

#### Scenario: no-history live capabilities are adoption signals

- GIVEN a live capability has a normative `openspec/specs/<capability>/spec.md`
- AND routing evidence finds no scanned proposal history for that capability
- WHEN maintainers review topology health
- THEN the capability MUST remain live unless an explicit OpenSpec lifecycle change removes it
- AND the no-history state MUST be treated as adoption or evidence coverage signal rather than an
  ownership failure

#### Scenario: residual governance cannot mutate SSOT directly

- GIVEN routing residuals identify invalid archived facets or no-history live capabilities
- WHEN maintainers choose a follow-up action
- THEN any mutation MUST occur through an explicit OpenSpec change against the affected SSOT
- AND routing artifacts MUST remain derived projections rather than mutable authority
