# Delta for openspec-validation

---

## MODIFIED Requirements

### Requirement: Capability Profile Validation Enforces Facet Coverage Policy

Repository OpenSpec validation MUST fail capability-local profiles that do not satisfy the tracked
dynamic facet coverage policy.

#### Scenario: missing required profile coverage axis fails validation

- GIVEN the dynamic facet registry marks `lifecycle` and `surface` as mandatory profile coverage
  axes
- AND a capability-local profile omits one of those axes from both `decision_axes` and
  `recommended_facets`
- WHEN `di-effect repo openspec check capability-profiles` runs
- THEN validation MUST fail
- AND the failure MUST identify the capability and missing required coverage axis

#### Scenario: missing authority coverage group fails validation

- GIVEN the dynamic facet registry declares an authority coverage group containing `authority`,
  `support_status`, and `backend_boundary`
- AND a capability-local profile declares none of those axes in `decision_axes` or
  `recommended_facets`
- WHEN `di-effect repo openspec check capability-profiles` runs
- THEN validation MUST fail
- AND the failure MUST identify the capability and accepted authority coverage axes

#### Scenario: invalid coverage policy fails before profile enforcement

- GIVEN the dynamic facet registry coverage policy references an axis not declared in the registry
- WHEN dynamic facet policy validation runs
- THEN validation MUST fail
- AND capability-profile checks MUST NOT treat the unknown coverage axis as satisfied

#### Scenario: invalid policy metadata fails before coverage consumers

- GIVEN the dynamic facet registry omits `[meta]` or declares invalid identity metadata
- WHEN dynamic facet policy validation runs
- THEN validation MUST fail before capability profile or active proposal coverage consumers treat
  the
  registry as valid
- AND accepted metadata MUST require positive integer `version`, `active` `status`, and `updated` in
  `YYYY-MM-DD` format

#### Scenario: shared coverage policy loader remains surface-neutral

- GIVEN capability profile validation and active proposal validation both load the dynamic facet
  coverage policy
- WHEN maintainers inspect the shared loader contract
- THEN the loader MUST describe the policy as dynamic facet coverage policy
- AND it MUST NOT describe the policy as capability-profile-only coverage
