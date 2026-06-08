## MODIFIED Requirements

### Requirement: Pipeline Spec Builder Registry Remains Importable

Pipeline spec proof policy MUST point at canonical importable builder callables.

#### Scenario: proof-lane live spec uses repository Markdown formatting

- GIVEN protected branch pre-push reports the proof-lane live spec as not formatted
- WHEN the drift is repaired
- THEN maintainers MUST run `di-effect docs format markdown` on that live spec file
- AND the repair MUST preserve existing proof-lane requirement semantics
