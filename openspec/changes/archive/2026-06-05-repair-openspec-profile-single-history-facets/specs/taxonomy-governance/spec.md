## ADDED Requirements

### Requirement: Single-History Profile Repairs Require Semantic Acceptance

The repository OpenSpec taxonomy MUST treat single-history profile pressure as derived review
evidence until maintainers explicitly accept it against the live capability owner object, primary
invariant, routing question, and tracked facet vocabulary.

#### Scenario: accepted single-history recommendation pressure updates local profiles

- GIVEN profile-repair evidence identifies one archived use of a valid facet value for one live
  capability
- AND maintainers confirm the value is stable routing metadata for that capability
- WHEN the single-history repair is applied
- THEN the value MUST be added to that capability's local `recommended_facets`
- AND the repaired profile MUST remain support metadata rather than normative ownership truth

#### Scenario: accepted single-history axis pressure updates local profiles

- GIVEN profile-repair evidence identifies one archived use of a valid facet axis for one live
  capability
- AND maintainers confirm the axis preserves the capability owner object and primary invariant
- WHEN the single-history repair is applied
- THEN the axis MUST be added to that capability's local `decision_axes`
- AND any recommended values for that axis MUST resolve through the tracked dynamic facet registry

#### Scenario: single-history repair stays capability local

- GIVEN maintainers accept single-history profile pressure
- WHEN they update OpenSpec taxonomy metadata
- THEN the mutation MUST occur only in the affected capability-local `capability.toml` or tracked
  facet registry
- AND it MUST NOT introduce a central facet-capability ownership matrix
