# Delta for taxonomy-governance

---

## MODIFIED Requirements

### Requirement: OpenSpec Control Plane Audit Stays Read Only

The repository OpenSpec taxonomy MUST make SDD control-plane ownership auditable without converting
diagnostic evidence into a second place to mutate ownership, facets, profiles, or history.

#### Scenario: audit residuals publish bounded disposition channels

- GIVEN an SDD control-plane audit identifies archived invalid facets, no-history capabilities,
  stale projections, or dirty workspace residue
- WHEN the audit classifies those rows as residual review signals
- THEN the audit MUST distinguish retained archive evidence, routing review, projection
  regeneration, and lifecycle closeout as bounded disposition channels
- AND those disposition channels MUST NOT rewrite archives, live specs, profiles, generated
  projections, or the dynamic facet registry directly
