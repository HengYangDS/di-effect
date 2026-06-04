## MODIFIED Requirements

### Requirement: CLI Inventory Sync Preserves Authored Content

Generated CLI inventory synchronization MUST update only the designated generated block in the
runbook surface, and governed Markdown surfaces MUST avoid dead Markdown links for non-tracked local
or runtime paths while preserving semantic visible link labels, configured authority-target labels,
and semantic reference keys across live records.

#### Scenario: full runbook CLI inventory projection stays synchronized before publication

- GIVEN command catalog changes alter public CLI inventory rows
- WHEN full policy validates generated documentation projections before protected branch publication
- THEN the generated CLI inventory block in `docs/guides/reference/runbook-registry.md` MUST match
  the output of `di-effect docs inventory sync`
- AND protected branch publication MUST fail until that generated runbook projection is synchronized
