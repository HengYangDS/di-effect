# Delta for taxonomy-governance

---

## ADDED Requirements

### Requirement: SDD Control Plane Audit Preserves Boundary Classes

The repository OpenSpec taxonomy MUST classify SDD control-plane surfaces by boundary role so
maintainers can audit SSOT, projection, validation gate, and residue responsibilities without
creating a second owner registry.

#### Scenario: audit classifies mutable truth separately from projections

- GIVEN maintainers audit the OpenSpec SDD control plane
- WHEN they classify live specs, capability-local profiles, dynamic facet policy, active changes,
  archive history, rendered taxonomy, routing signals, and profile-repair plans
- THEN live specs, capability-local profiles, dynamic facet policy, active changes, and archive
  history MUST be classified as distinct mutable truth surfaces
- AND rendered taxonomy, routing signals, and profile-repair plans MUST be classified as derived
  projections rather than mutable owner truth

#### Scenario: audit keeps validation gates separate from truth surfaces

- GIVEN OpenSpec validation commands enforce change completeness, spec deltas, live-spec scope,
  capability profiles, taxonomy synchronization, artifact paths, official validation, and archive
  layout
- WHEN maintainers audit SDD control-plane coverage
- THEN those commands MUST be classified as validation gates over SSOT or projection surfaces
- AND the gates MUST NOT become additional places to define capability ownership, facet policy, or
  lifecycle truth

#### Scenario: audit residuals stay review evidence

- GIVEN an SDD control-plane audit identifies archived invalid facets, no-history capabilities,
  stale projections, or dirty workspace residue
- WHEN maintainers choose remediation
- THEN the residual MUST remain review evidence until an explicit OpenSpec change mutates the
  affected SSOT
- AND the audit MUST NOT rewrite archives, live specs, profiles, or the dynamic facet registry
  directly
