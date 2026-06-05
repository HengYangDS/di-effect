# Delta for taxonomy-governance

---

## MODIFIED Requirements

### Requirement: Capability Profile Coverage Policy Stays In The Facet Registry

The repository OpenSpec taxonomy MUST keep minimum capability-profile facet coverage policy in the
tracked dynamic facet registry while preserving capability-local profiles as support metadata and
live spec paths as ownership truth.

#### Scenario: coverage policy references registered axes

- GIVEN `.config/tooling/repo/openspec_dynamic_facets.toml` declares capability-profile coverage
  policy
- WHEN maintainers update required coverage axes or authority axis groups
- THEN each referenced axis MUST resolve through the tracked dynamic facet registry
- AND the repository MUST NOT introduce a second central capability registry for coverage policy

#### Scenario: facet registry carries policy identity metadata

- GIVEN `.config/tooling/repo/openspec_dynamic_facets.toml` declares `[meta]` with policy identity
  metadata
- WHEN maintainers update dynamic facet policy version, status, or update date
- THEN that metadata MUST remain in the same tracked dynamic facet registry as the axis and coverage
  policy tables
- AND the repository MUST NOT introduce a second dynamic facet policy metadata registry

#### Scenario: authority coverage accepts equivalent authority dimensions

- GIVEN a capability profile must express authority coverage
- WHEN the tracked coverage policy declares an authority axis group
- THEN the profile MAY satisfy that group through any declared group member such as `authority`,
  `support_status`, or `backend_boundary`
- AND the policy MUST NOT force every capability to declare semantically irrelevant facet axes

#### Scenario: profile coverage remains support metadata

- GIVEN a capability-local profile declares required coverage axes and an authority coverage axis
- WHEN maintainers resolve the normative OpenSpec owner
- THEN `openspec/specs/<capability>/spec.md` MUST remain the owner truth
- AND the coverage metadata MUST remain routing and review support rather than a second owner layer

#### Scenario: coverage policy naming stays surface-neutral

- GIVEN the tracked dynamic facet coverage policy is used by capability profiles and active
  proposals
- WHEN repository tooling documents or exposes the shared policy loader
- THEN it MUST use surface-neutral dynamic facet coverage terminology
- AND it MUST NOT describe the shared policy as profile-only authority
