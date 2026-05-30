## MODIFIED Requirements

### Requirement: CLI Inventory Sync Preserves Authored Content

Generated CLI inventory synchronization MUST update only the designated generated block in the
runbook surface, and governed Markdown surfaces MUST avoid dead Markdown links for non-tracked local
or runtime paths while preserving semantic visible link labels and semantic reference keys across
live records.

#### Scenario: semantic reference label checks can audit archived records explicitly

- GIVEN a tracked Markdown document lives under an `archive` path segment
- AND a maintainer intentionally includes that archive path in a reference-label cleanup
- WHEN `di-effect docs check content reference-labels --include-archive <path>` runs
- THEN the checker MUST evaluate semantic visible link labels for that archived path
- AND it MUST report generic labels such as `source` or `reference`
- BUT default reference-label scans without `--include-archive` MUST continue to skip archived
  records
