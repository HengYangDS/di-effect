# Delta for openspec-validation

---

## MODIFIED Requirements

### Requirement: SDD Control Plane Audit Evidence Is Read Only

Repository OpenSpec validation evidence MUST support SDD control-plane audits by preserving
boundary-class diagnostics as review evidence and by leaving SSOT mutation to explicit OpenSpec
changes.

#### Scenario: audit integrity verifies summary count surfaces

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its integrity object
- THEN integrity MUST verify that top-level and boundary-class summary counts match row-level audit
  evidence
- AND mismatched summary fields MUST be reported as review evidence
- AND the audit command MUST remain read-only and non-blocking
