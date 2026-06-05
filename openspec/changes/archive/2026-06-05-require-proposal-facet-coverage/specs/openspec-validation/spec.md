# Delta for openspec-validation

---

## ADDED Requirements

### Requirement: Active Proposal Validation Enforces Facet Coverage Policy

Repository OpenSpec validation MUST require active proposal capability bullets to declare dynamic
facet metadata that satisfies the tracked facet coverage policy.

#### Scenario: missing active proposal coverage facet fails validation

- GIVEN the dynamic facet coverage policy marks `lifecycle` and `surface` as mandatory axes
- AND an active proposal capability bullet omits one of those facet axes
- WHEN `di-effect repo openspec check change-completeness` runs
- THEN validation MUST fail
- AND the failure MUST identify the capability and missing coverage axis

#### Scenario: missing active proposal authority facet fails validation

- GIVEN the dynamic facet coverage policy declares an authority axis group
- AND an active proposal capability bullet declares none of the group axes
- WHEN `di-effect repo openspec check change-completeness` runs
- THEN validation MUST fail
- AND the failure MUST identify the capability and accepted authority coverage axes

#### Scenario: archived proposals are not retroactively failed

- GIVEN archived proposal history predates mandatory facet coverage
- WHEN routing evidence reads the archived proposal text
- THEN the parser MUST preserve the proposal entries without requiring new facet coverage
- AND active change completeness MUST remain the gate that enforces the stricter rule
