# Document Lifecycle Delta

## MODIFIED Requirements

### Requirement: CLI Inventory Sync Preserves Authored Content

Generated CLI inventory synchronization MUST update only the designated generated block in the
runbook surface, and governed Markdown surfaces MUST avoid dead Markdown links for non-tracked local
or runtime paths while preserving semantic visible link labels and semantic reference keys across
live records.

#### Scenario: package and tool READMEs use semantic reference keys

- GIVEN a live package README under `packages/*/README.md` or a live tool README under
  `tools/**/*.md`
- AND the file uses reference-style Markdown links or definitions
- WHEN `di-effect docs check content reference-labels` evaluates the document
- THEN generic ordinal keys such as `[ref-1]` MUST be reported before merge
- AND accepted keys MUST use the native Markdown policy prefix taxonomy as `<prefix>-<meaning>`
- AND visible link labels such as `source` or `reference` MUST still be rejected when they hide the
  target role
- AND archived historical documents MUST remain outside this live README rule
