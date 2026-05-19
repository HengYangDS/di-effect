# openspec-validation Spec Delta

## ADDED Requirements

### Requirement: Live Spec Diff Guards Scenario Retention

Repo-local OpenSpec validation MUST detect accidental live-spec scenario deletion after archive or
manual spec edits.

#### Scenario: removed scenarios require explicit removal or rename deltas

- GIVEN a changed live spec under `openspec/specs/<capability>/spec.md`
- WHEN the changed diff removes one or more `#### Scenario:` headings
- AND the changed OpenSpec delta surface does not declare `## REMOVED Requirements` or
  `## RENAMED Requirements`
- THEN the repo-local OpenSpec guard MUST fail with the removed scenario headings and remediation
  guidance

#### Scenario: explicit removal or rename delta satisfies the guard

- GIVEN a changed live spec removes scenario headings
- WHEN the changed OpenSpec delta surface declares removed or renamed requirements
- THEN the live-spec diff guard MAY pass
- AND official OpenSpec validation and repo-local archive layout checks MUST still run separately
