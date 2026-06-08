# document-lifecycle Delta

## MODIFIED Requirements

### Requirement: CLI Inventory Sync Preserves Authored Content

Generated CLI inventory synchronization MUST update only the designated generated block in the
runbook surface, governed Markdown surfaces MUST avoid dead Markdown links for non-tracked local or
runtime paths while preserving semantic visible link labels, configured authority-target labels, and
semantic reference keys across live records, and proof helpers MUST read curated inventory table
fixtures without requiring generated block markers.

#### Scenario: runbook inventory parser accepts curated markerless tables

- GIVEN a proof fixture contains a curated runbook CLI inventory table without generated block
  markers
- WHEN the runbook inventory parser loads the fixture
- THEN it MUST parse valid command, purpose, example, and source cells from the markerless table
- AND generated marker blocks MUST remain the preferred authority when both markers are present
- AND half-marked generated inventory content MUST remain fail-closed
