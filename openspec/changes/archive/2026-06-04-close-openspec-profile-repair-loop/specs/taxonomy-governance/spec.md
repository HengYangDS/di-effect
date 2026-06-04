## ADDED Requirements

### Requirement: Profile Repair Runbook Preserves SSOT Boundaries

The repository OpenSpec taxonomy MUST document the SSOT boundaries and maintenance workflow for
capability owners, capability-local profiles, the dynamic facet registry, routing evidence, and
profile repair candidates.

#### Scenario: runbook separates facts from projections

- GIVEN maintainers inspect profile repair output
- WHEN the runbook describes OpenSpec topology repair
- THEN it MUST identify live capability specs, capability-local profiles, and the dynamic facet
  registry as the only mutable SSOT locations
- AND it MUST identify routing signals and profile repair plans as derived review projections

#### Scenario: repair decisions require explicit OpenSpec changes

- GIVEN a profile repair candidate suggests a capability profile or facet registry update
- WHEN maintainers choose to apply the repair
- THEN the runbook MUST require an explicit OpenSpec change for the mutation
- AND it MUST NOT permit direct automatic edits from the repair plan
