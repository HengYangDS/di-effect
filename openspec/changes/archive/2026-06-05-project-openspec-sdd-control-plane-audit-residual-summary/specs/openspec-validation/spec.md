# Delta for openspec-validation

---

## MODIFIED Requirements

### Requirement: SDD Control Plane Audit Evidence Is Read Only

Repository OpenSpec validation evidence MUST support SDD control-plane audits by preserving
boundary-class diagnostics as review evidence and by leaving SSOT mutation to explicit OpenSpec
changes.

#### Scenario: audit payload summarizes residual dispositions

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its JSON payload
- THEN the payload MUST include a residual summary object
- AND the residual summary MUST count residual rows by disposition token and resolution channel
- AND the top-level summary MUST expose residual disposition and resolution-channel cardinality as
  scalar counts

#### Scenario: audit residual summary remains row-derived

- GIVEN residual rows publish disposition and resolution-channel metadata
- WHEN residual summary counts are rendered
- THEN the summary MUST be derived from those rows
- AND it MUST NOT mutate residual rows, OpenSpec truth surfaces, generated projections, or
  validation gate definitions
