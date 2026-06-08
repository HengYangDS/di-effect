# document-lifecycle Delta

## ADDED Requirements

### Requirement: DocOS Relation Integrity Runs In Routine Gates

DocOS relation integrity MUST participate in routine documentation validation paths that can change
or depend on registry subject-authority metadata.

#### Scenario: fast docs checks include relation integrity

- GIVEN changed documentation paths trigger DocOS registry sync during `di-effect docs check fast`
- WHEN the fast docs check executes DocOS preflight steps
- THEN it MUST run relation integrity after registry sync
- AND it MUST run relation integrity before DocOS artifact freshness checks

#### Scenario: docs policy includes relation integrity

- GIVEN repository policy builds documentation governance steps
- WHEN the docs policy catalog is assembled
- THEN it MUST include relation integrity alongside registry validation
- AND relation integrity MUST call the canonical
  `di-effect docs check governance relation-integrity` surface

#### Scenario: registry edits trigger relation integrity before commit

- GIVEN a local commit changes registry relation truth or the relation-integrity runtime
- WHEN pre-commit evaluates documentation governance hooks
- THEN it MUST run the canonical relation-integrity command before the commit is accepted
