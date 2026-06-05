## ADDED Requirements

### Requirement: Profile Repair Applies Confirmed Recommendation Gaps Locally

The repository OpenSpec taxonomy MUST repair confirmed high-history facet recommendation gaps in
capability-local profiles without introducing a central facet-to-capability ownership matrix.

#### Scenario: repeated recommendation pressure updates the local profile

- GIVEN profile-repair evidence identifies repeated historical use of a valid facet value for one
  live capability
- AND maintainers confirm the value is stable routing metadata for that capability
- WHEN the repair is applied
- THEN the value MUST be added to that capability's local `capability.toml`
- AND live capability ownership MUST remain anchored to the capability's `spec.md`

#### Scenario: profile repairs do not rewrite history

- GIVEN archived proposal metadata created the high-history recommendation pressure
- WHEN maintainers repair a capability profile
- THEN the archived proposal text MUST remain unchanged
- AND the repaired profile MUST serve as current routing metadata for future review
