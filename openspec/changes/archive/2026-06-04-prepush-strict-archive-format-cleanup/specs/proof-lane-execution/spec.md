## MODIFIED Requirements

### Requirement: Pre-Push Strict Quality Audits Block Branch Publication

Protected branch publication proof lanes MUST run the full strict quality audit before remote ref
mutation when the changed range touches governance-critical repository surfaces.

#### Scenario: strict audit rejects accumulated archived OpenSpec Markdown formatter residue

- GIVEN the protected publication range includes archived OpenSpec change documents from multiple
  local task closeouts
- AND one or more archived documents have not been normalized by `di-effect docs format markdown`
- WHEN the full pre-push strict-quality audit evaluates Markdown formatting
- THEN the publication attempt MUST fail before pushing
- AND the remediation MUST remain the repository Markdown formatter for every affected archive file
