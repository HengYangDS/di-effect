# Delta for openspec-validation

---

## MODIFIED Requirements

### Requirement: SDD Control Plane Audit Evidence Is Read Only

Repository OpenSpec validation evidence MUST support SDD control-plane audits by preserving
boundary-class diagnostics as review evidence and by leaving SSOT mutation to explicit OpenSpec
changes.

#### Scenario: audit row inventory has a canonical owner

- GIVEN the control-plane audit builds read-only OpenSpec SDD evidence rows
- WHEN report assembly consumes those rows
- THEN the row inventory MUST be owned by a canonical inventory module
- AND report rendering MUST NOT be the source of truth for row definitions
- AND extracting the inventory MUST preserve the emitted row evidence
