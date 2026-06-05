# Delta for taxonomy-governance

---

## ADDED Requirements

### Requirement: Active Proposal Facet Coverage Uses Registry Policy

The repository OpenSpec taxonomy MUST treat active proposal facet coverage as a projection of the
tracked dynamic facet coverage policy rather than as a separate SDD routing registry.

#### Scenario: proposal coverage policy has one SSOT

- GIVEN `.config/tooling/repo/openspec_dynamic_facets.toml` declares required coverage axes and
  authority axis groups
- WHEN active proposal validation evaluates dynamic facet coverage
- THEN it MUST use that tracked policy
- AND it MUST NOT introduce proposal-specific facet coverage rules elsewhere

#### Scenario: active proposal facets remain routing context

- GIVEN an active proposal capability bullet declares required dynamic facet coverage
- WHEN maintainers resolve the normative capability owner
- THEN the direct capability name and matching delta spec MUST remain the owner truth
- AND facet metadata MUST remain routing and review context rather than a second owner layer
