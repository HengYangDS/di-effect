# Delta for openspec-validation

---

## MODIFIED Requirements

### Requirement: SDD Control Plane Audit Evidence Is Read Only

Repository OpenSpec validation evidence MUST support SDD control-plane audits by preserving
boundary-class diagnostics as review evidence and by leaving SSOT mutation to explicit OpenSpec
changes.

#### Scenario: audit row construction uses a canonical contract

- GIVEN the control-plane audit inventory builds read-only evidence rows
- WHEN a row is emitted
- THEN required row fields MUST be populated through canonical row contract builders
- AND the inventory module MUST NOT duplicate the row shape contract
- AND using the row contract builders MUST preserve emitted row evidence
