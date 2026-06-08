# document-lifecycle Delta

## ADDED Requirements

### Requirement: DocOS Relation Integrity Gate

DocOS governance MUST provide a relation-integrity check that validates registry-owned
subject-authority metadata before documentation cleanup depends on it.

#### Scenario: canonical subject ownership stays singular

- GIVEN registry rows declare `canonical_for` values
- WHEN relation integrity runs
- THEN each canonical subject MUST have at most one active canonical owner
- AND archived, deprecated, superseded, derived, or historical rows MUST NOT declare canonical
  ownership

#### Scenario: path-like relation targets resolve

- GIVEN registry rows declare `derived_from`, `supersedes`, `superseded_by`, or `evidence_refs`
- WHEN relation integrity runs
- THEN every path-like target MUST resolve to a registered registry row
- AND every registered target MUST exist on disk

#### Scenario: supersession edges are symmetric

- GIVEN a registry row declares `supersedes` or `superseded_by`
- WHEN relation integrity runs
- THEN the paired target row MUST declare the inverse relation
