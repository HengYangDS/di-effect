# Delta for openspec-validation

---

## MODIFIED Requirements

### Requirement: SDD Control Plane Audit Evidence Is Read Only

Repository OpenSpec validation evidence MUST support SDD control-plane audits by preserving
boundary-class diagnostics as review evidence and by leaving SSOT mutation to explicit OpenSpec
changes.

#### Scenario: audit residual rows publish bounded disposition

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds residual review rows
- THEN each residual row MUST publish a residual disposition token
- AND each residual row MUST publish a resolution channel and closure action
- AND those fields MUST remain read-only evidence rather than direct mutation authority

#### Scenario: audit integrity checks residual disposition metadata

- GIVEN an audit row is classified as a residual signal
- WHEN the audit integrity object is built
- THEN the integrity object MUST check that the residual row publishes a known residual disposition
- AND it MUST check that the residual row publishes a known resolution channel
- AND missing residual disposition metadata MUST be reported as review evidence without making the
  audit command a blocking gate
