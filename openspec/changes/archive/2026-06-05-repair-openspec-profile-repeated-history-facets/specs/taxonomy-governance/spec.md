## ADDED Requirements

### Requirement: Repeated Profile Repairs Stay Capability Local

The repository OpenSpec taxonomy MUST repair confirmed repeated-history profile pressure in the
owning capability-local profile without changing live capability ownership or introducing central
facet ownership truth.

#### Scenario: repeated recommendation pressure updates recommended facets

- GIVEN profile-repair evidence identifies repeated archived use of a valid facet value for one live
  capability
- AND maintainers confirm the value preserves the capability owner object and primary invariant
- WHEN the repeated-history repair is applied
- THEN the value MUST be added to that capability's local `recommended_facets`
- AND the repaired profile MUST remain support metadata rather than normative ownership truth

#### Scenario: repeated axis pressure updates decision axes

- GIVEN profile-repair evidence identifies repeated archived use of a valid facet axis for one live
  capability
- AND maintainers confirm the axis is stable routing metadata for that capability
- WHEN the repeated-history repair is applied
- THEN the axis MUST be added to that capability's local `decision_axes`
- AND any recommended values for that axis MUST resolve through the tracked dynamic facet registry

#### Scenario: single-history pressure remains advisory

- GIVEN profile-repair evidence identifies only one archived use of a valid facet value or axis
- WHEN maintainers apply a repeated-history repair batch
- THEN that single-history pressure MAY remain in the advisory profile-repair queue
- AND it MUST NOT force an automatic profile mutation
