# document-lifecycle Delta

## ADDED Requirements

### Requirement: DocOS Semantic Audits Remain Evidence Until Promoted

DocOS semantic audits MUST record archive, freshness, uniqueness, registry, and relation facts as
evidence snapshots unless a subsequent governed change promotes repeatable audit generation or
blocking policy.

#### Scenario: semantic audit records current cleanup candidates

- GIVEN maintainers need a full DocOS semantic baseline before cleanup
- WHEN they create a semantic audit dossier
- THEN the dossier MUST identify archive candidates, freshness findings, uniqueness findings,
  registry identity state, and relation-integrity state
- AND it MUST distinguish immediate cleanup candidates from future automation or policy candidates

#### Scenario: semantic audit does not become authority

- GIVEN a semantic audit dossier records current findings
- WHEN it disagrees with the registry, fact ledger, live specs, ADR/DEC, or operations authority
- THEN those canonical surfaces MUST remain authoritative
- AND the audit dossier MUST be treated as evidence to refresh or promote through a subsequent
  governed transition
