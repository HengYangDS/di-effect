## MODIFIED Requirements

### Requirement: DocOS Registry Materialization Is Clock-Stable

DocOS registry materialization MUST keep generated registry outputs deterministic across
wall-clock-only changes, and MUST update generated freshness dates only when the registry content
itself changes.

#### Scenario: full DocOS catalog projection stays synchronized before publication

- GIVEN tracked documentation changes add, remove, or resize governed document entries
- WHEN full policy validates DocOS control artifacts before protected branch publication
- THEN `docs/_meta/catalog.json` MUST match the output of `di-effect docs artifacts control`
- AND protected branch publication MUST fail until the tracked catalog projection is synchronized
