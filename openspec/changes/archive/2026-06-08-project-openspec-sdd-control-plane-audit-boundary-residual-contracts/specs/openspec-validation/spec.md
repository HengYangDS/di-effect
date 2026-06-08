# Delta for openspec-validation

---

## MODIFIED Requirements

### Requirement: SDD Control Plane Audit Evidence Is Read Only

Repository OpenSpec validation evidence MUST support SDD control-plane audits by preserving
boundary-class diagnostics as review evidence and by leaving SSOT mutation to explicit OpenSpec
changes.

#### Scenario: audit rows publish boundary rationale

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its JSON payload
- THEN each audit row MUST publish a boundary rationale
- AND the rationale MUST explain the row boundary classification without granting mutation authority

#### Scenario: audit integrity verifies boundary rationale and residual combinations

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its integrity object
- THEN integrity MUST verify that rows publish boundary rationale
- AND integrity MUST verify that residual disposition and resolution-channel combinations are known
- AND missing rationale or incompatible residual combinations MUST be reported as review evidence
