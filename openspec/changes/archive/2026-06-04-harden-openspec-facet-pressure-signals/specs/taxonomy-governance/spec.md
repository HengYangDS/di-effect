# Delta for taxonomy-governance

---

## ADDED Requirements

### Requirement: Facet Pressure Remains Derived Review Evidence

The repository OpenSpec taxonomy MUST treat valid facet pressure that falls outside a capability
profile as derived review evidence rather than as ownership truth or an automatic topology rewrite.

#### Scenario: valid facet pressure does not create a new owner

- GIVEN routing-signal evidence finds a valid facet axis or value used with a live capability
- AND that axis or value is not declared in the capability-local profile
- WHEN maintainers inspect topology health
- THEN the evidence MUST be reported as facet pressure for review
- AND the live `openspec/specs/<capability>/spec.md` path MUST remain the normative owner

#### Scenario: repeated pressure guides profile or registry repair

- GIVEN the same valid facet pressure appears repeatedly across proposal history
- WHEN maintainers evaluate a repair
- THEN they MUST decide whether to update the capability-local profile, update the facet registry,
  or leave the pressure as historical evidence
- AND they MUST NOT split a capability unless the owner object, primary invariant, or authoritative
  semantic layer changes
