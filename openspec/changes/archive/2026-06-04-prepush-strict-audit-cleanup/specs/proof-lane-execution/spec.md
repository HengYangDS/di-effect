## MODIFIED Requirements

### Requirement: Pre-Push Strict Quality Audits Block Branch Publication

Protected branch publication proof lanes MUST run the full strict quality audit before remote ref
mutation when the changed range touches governance-critical repository surfaces.

#### Scenario: strict audit rejects stale annotation and Markdown formatter residue

- GIVEN the protected publication range includes changed tests and archived OpenSpec Markdown
- WHEN the full pre-push strict-quality audit runs
- THEN Ruff annotation rules MUST reject untyped local helper functions in changed tests
- AND Markdown formatter checks MUST reject archived OpenSpec proposals that drift from the
  repository Markdown formatter
- AND both findings MUST be repaired before remote branch publication proceeds
