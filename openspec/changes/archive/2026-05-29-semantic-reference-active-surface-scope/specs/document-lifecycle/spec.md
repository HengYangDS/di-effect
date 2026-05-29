## MODIFIED Requirements

### Requirement: CLI Inventory Sync Preserves Authored Content

Generated CLI inventory synchronization MUST update only the designated generated block in the
runbook surface, and governed Markdown surfaces MUST avoid dead Markdown links for non-tracked local
or runtime paths while preserving semantic visible link labels and semantic reference keys across
live records.

#### Scenario: active repository surfaces use semantic reference keys

- GIVEN a live Markdown document is an active repository entrypoint, top-level subsystem README,
  live OpenSpec spec, active OpenSpec change document, or tracked skill Markdown file
- AND that document uses reference-style Markdown links or definitions
- WHEN `di-effect docs check content reference-labels` evaluates the document
- THEN generic ordinal keys such as `[ref-1]` MUST be reported before merge
- AND every accepted reference key MUST use the native Markdown policy prefix taxonomy as
  `<prefix>-<meaning>`
- AND the scope, disallowed key patterns, allowed prefixes, and archive exclusions MUST come from
  `.config/tooling/repo/doc_native_markdown.toml`
- AND archived OpenSpec changes or archived historical documents MUST remain excluded from this
  active-surface rule
