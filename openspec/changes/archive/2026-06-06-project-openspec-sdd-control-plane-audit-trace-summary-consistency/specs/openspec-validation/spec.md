# Delta for openspec-validation

---

## MODIFIED Requirements

### Requirement: SDD Control Plane Audit Evidence Is Read Only

Repository OpenSpec validation evidence MUST support SDD control-plane audits by preserving
boundary-class diagnostics as review evidence and by leaving SSOT mutation to explicit OpenSpec
changes.

#### Scenario: audit payload summarizes trace evidence kinds

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its JSON payload
- THEN the payload MUST include a trace summary object
- AND the trace summary MUST count rows by trace kind

#### Scenario: audit integrity verifies trace summary consistency

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its integrity object
- THEN integrity MUST verify that row trace kinds match row trace fields
- AND integrity MUST verify that the trace summary matches row-level trace evidence
- AND mismatched trace fields MUST be reported as review evidence
