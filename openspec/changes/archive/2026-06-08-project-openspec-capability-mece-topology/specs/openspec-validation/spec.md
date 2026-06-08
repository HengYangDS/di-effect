# Delta: OpenSpec Capability MECE Topology

---

## MODIFIED Requirements

### Requirement: Capability Registry And Taxonomy Projection Stay Consistent

Repository OpenSpec validation MUST fail when capability-local decision axes and recommended facet
axes drift from one another.

#### Scenario: decision axes require recommended facet values

- GIVEN a capability-local profile declares a `decision_axes` entry
- AND the profile omits that axis from `recommended_facets`
- WHEN `di-effect repo openspec check capability-profiles` validates the profile
- THEN the check MUST fail with the capability and missing axis
- AND the profile MUST remain the SSOT for deciding which recommended facet values belong to that
  axis
