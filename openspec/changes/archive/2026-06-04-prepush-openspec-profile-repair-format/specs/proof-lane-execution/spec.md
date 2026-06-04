## MODIFIED Requirements

### Requirement: Pre-Push Strict Quality Audits Block Branch Publication

Protected branch publication proof lanes MUST run the full strict quality audit before remote ref
mutation when the changed range touches governance-critical repository surfaces.

#### Scenario: strict audit rejects governed reference-guide Markdown formatter residue

- GIVEN the protected publication range includes a governed reference guide under `docs/guides`
- AND that guide has not been normalized by `di-effect docs format markdown`
- WHEN the full pre-push strict-quality audit evaluates Markdown formatting
- THEN the publication attempt MUST fail before pushing
- AND the remediation MUST remain the repository Markdown formatter for the affected guide
