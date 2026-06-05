# Delta for taxonomy-governance

---

## ADDED Requirements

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
