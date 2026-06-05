# Delta for openspec-validation

---

## MODIFIED Requirements

### Requirement: Capability Profile Validation Enforces Facet Coverage Policy

Repository OpenSpec validation MUST fail capability-local profiles that do not satisfy the tracked
dynamic facet coverage policy.

#### Scenario: shared coverage policy loader remains surface-neutral

- GIVEN capability profile validation and active proposal validation both load the dynamic facet
  coverage policy
- WHEN maintainers inspect the shared loader contract
- THEN the loader MUST describe the policy as dynamic facet coverage policy
- AND it MUST NOT describe the policy as capability-profile-only coverage

### Requirement: Active Proposal Validation Enforces Facet Coverage Policy

Repository OpenSpec validation MUST require active proposal capability bullets to declare dynamic
facet metadata that satisfies the tracked facet coverage policy.

#### Scenario: active proposal validation reuses the shared coverage policy loader

- GIVEN active proposal validation requires dynamic facet coverage
- WHEN it loads coverage policy
- THEN it MUST use the same tracked dynamic facet coverage policy loader as capability profile
  validation
- AND it MUST NOT define proposal-local coverage axes or authority axis groups
