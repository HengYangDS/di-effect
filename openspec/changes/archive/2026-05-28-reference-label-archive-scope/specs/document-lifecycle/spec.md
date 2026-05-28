## MODIFIED Requirements

### Requirement: CLI Inventory Sync Preserves Authored Content

Generated CLI inventory synchronization MUST update only the designated generated block in the
runbook surface, and governed docs MUST avoid dead Markdown links for non-tracked local or runtime
paths.

#### Scenario: semantic reference label checks skip archived records

- GIVEN a tracked Markdown document lives under an `archive` path segment
- WHEN documentation content checks scan semantic reference labels
- THEN the checker MUST skip that archived document
- AND historical `source` link labels in archived records MUST NOT require rewrite
- AND live documentation surfaces outside archive paths MUST remain governed by semantic link-label
  validation
