## MODIFIED Requirements

### Requirement: CLI Inventory Sync Preserves Authored Content

Generated CLI inventory synchronization MUST update only the designated generated block in the
runbook surface, and governed Markdown surfaces MUST avoid dead Markdown links for non-tracked local
or runtime paths while preserving semantic visible link labels, configured authority-target labels,
and semantic reference keys across live records.

#### Scenario: all live governed docs use semantic reference keys

- GIVEN a live non-archive Markdown document under docs, rules, skills, system, OpenSpec specs, or
  an active OpenSpec change
- AND that document uses reference-style Markdown links or definitions
- WHEN `di-effect docs check content reference-labels` evaluates that document
- THEN generic ordinal keys such as `[ref-1]` MUST be reported before merge
- AND accepted keys MUST use the native Markdown policy prefix taxonomy as `<prefix>-<meaning>`
- AND generated decision projection code MUST emit semantic keys rather than ordinal fallback keys
- AND archived historical documents and negative proof fixtures MAY retain ordinal examples only as
  rejection or history evidence
