# Delta for taxonomy-governance

---

## MODIFIED Requirements

### Requirement: Capability Profile Coverage Policy Stays In The Facet Registry

The repository OpenSpec taxonomy MUST keep minimum capability-profile facet coverage policy in the
tracked dynamic facet registry while preserving capability-local profiles as support metadata and
live spec paths as ownership truth.

#### Scenario: coverage policy naming stays surface-neutral

- GIVEN the tracked dynamic facet coverage policy is used by capability profiles and active
  proposals
- WHEN repository tooling documents or exposes the shared policy loader
- THEN it MUST use surface-neutral dynamic facet coverage terminology
- AND it MUST NOT describe the shared policy as profile-only authority
