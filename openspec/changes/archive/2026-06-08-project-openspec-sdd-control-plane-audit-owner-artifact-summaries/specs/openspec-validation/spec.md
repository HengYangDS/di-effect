# Delta for openspec-validation

---

## MODIFIED Requirements

### Requirement: SDD Control Plane Audit Evidence Is Read Only

Repository OpenSpec validation evidence MUST support SDD control-plane audits by preserving
boundary-class diagnostics as review evidence and by leaving SSOT mutation to explicit OpenSpec
changes.

#### Scenario: audit payload summarizes owner capabilities and artifacts

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its JSON payload
- THEN the payload MUST include owner-capability and artifact-path summaries
- AND those summaries MUST be derived from row-level audit evidence

#### Scenario: audit integrity verifies owner and artifact summaries

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its integrity object
- THEN integrity MUST verify that owner and artifact summaries match row-level audit evidence
- AND mismatched owner or artifact summary fields MUST be reported as review evidence
