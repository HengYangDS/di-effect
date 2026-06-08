# Delta for openspec-validation

---

## MODIFIED Requirements

### Requirement: SDD Control Plane Audit Evidence Is Read Only

Repository OpenSpec validation evidence MUST support SDD control-plane audits by preserving
boundary-class diagnostics as review evidence and by leaving SSOT mutation to explicit OpenSpec
changes.

#### Scenario: audit rows publish lifecycle facet bridge metadata

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its JSON payload
- THEN each audit row MUST publish lifecycle-stage and facet-dimension bridge metadata
- AND bridge metadata MUST remain read-only evidence rather than facet vocabulary authority

#### Scenario: audit payload summarizes lifecycle facet bridge coverage

- GIVEN audit rows publish lifecycle/facet bridge metadata
- WHEN the command builds its JSON payload and Markdown report
- THEN the payload MUST include a bridge summary derived from rows
- AND Markdown MUST render lifecycle-stage and facet-dimension counts

#### Scenario: audit integrity verifies lifecycle facet bridge evidence

- GIVEN an operator runs `di-effect repo openspec control-plane-audit`
- WHEN the command builds its integrity object
- THEN integrity MUST verify bridge metadata presence and known lifecycle/facet tokens
- AND integrity MUST verify that the bridge summary matches row-level bridge evidence
- AND bridge issues MUST be reported as review evidence without making the audit command blocking
