# document-lifecycle Delta

## MODIFIED Requirements

### Requirement: CLI Inventory Sync Preserves Authored Content

Generated CLI inventory synchronization MUST update only the designated generated block in the
runbook surface, governed Markdown surfaces MUST avoid dead Markdown links for non-tracked local or
runtime paths while preserving semantic visible link labels, configured authority-target labels, and
semantic reference keys across live records, and proof helpers MUST read curated inventory table
fixtures without requiring generated block markers.

#### Scenario: docs changed-only empty scope does not widen reference-label validation

- GIVEN policy runs in docs changed-only mode
- AND the resolved changed docs Markdown target set is empty
- WHEN the policy step catalog is assembled
- THEN semantic reference-label validation MUST be disabled with the other docs Markdown checks
- AND the policy MUST NOT invoke `di-effect docs check content reference-labels` without explicit
  targets as a fallback full docs scan
