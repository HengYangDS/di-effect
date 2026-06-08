## ADDED Requirements

### Requirement: Post-Policy DocOS Artifact Repairs Use Artifact Control

Generated DocOS metadata repairs discovered during strict publication proof MUST refresh through the
DocOS artifact control command.

#### Scenario: stale control artifacts refresh through artifact control

- GIVEN full policy reports `docs/_meta/catalog.json` or `docs/_meta/fact_ledger.json` as stale
- WHEN maintainers repair the generated artifact drift
- THEN they MUST run `di-effect docs artifacts control`
- AND `di-effect docs artifacts control --check` MUST pass before publication resumes
