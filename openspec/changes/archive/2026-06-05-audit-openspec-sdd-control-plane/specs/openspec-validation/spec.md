# Delta for openspec-validation

---

## ADDED Requirements

### Requirement: SDD Control Plane Audit Evidence Is Read Only

Repository OpenSpec validation evidence MUST support SDD control-plane audits by preserving
boundary-class diagnostics as review evidence and by leaving SSOT mutation to explicit OpenSpec
changes.

#### Scenario: audit evidence enumerates boundary coverage

- GIVEN maintainers audit OpenSpec SDD control-plane coverage
- WHEN validation evidence is gathered
- THEN the evidence MUST identify the relevant SSOT surfaces, derived projections, validation gates,
  and residual review signals
- AND each item MUST retain enough path or command identity for maintainers to trace it back to the
  owning surface

#### Scenario: audit evidence does not mutate control-plane surfaces

- GIVEN validation evidence reports missing coverage, stale projections, archived diagnostics, or
  workspace residue
- WHEN the audit completes
- THEN the evidence MUST remain read-only
- AND any mutation to live specs, capability profiles, dynamic facet policy, active changes,
  archive history, or generated projections MUST occur through a separate explicit OpenSpec change

#### Scenario: audit evidence distinguishes gaps from owner decisions

- GIVEN an audit identifies an uncovered facet, duplicated subject, missing gate, stale projection,
  or residual archive diagnostic
- WHEN maintainers review the finding
- THEN the finding MUST be classified as a gap or residual signal
- AND it MUST NOT imply a capability split, owner merge, facet registry mutation, or archive rewrite
  until maintainers accept that remediation through the normal change lifecycle
