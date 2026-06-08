## MODIFIED Requirements

### Requirement: CLI Inventory Sync Preserves Authored Content

Generated CLI inventory synchronization MUST update only the designated generated block in the
runbook surface, governed Markdown surfaces MUST avoid dead Markdown links for non-tracked local or
runtime paths while preserving semantic visible link labels, configured authority-target labels, and
semantic reference keys across live records, and proof helpers MUST read curated inventory table
fixtures without requiring generated block markers.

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

#### Scenario: all live governed docs use semantic reference keys

- GIVEN a live non-archive Markdown document under docs, examples, rules, skills, system, OpenSpec
  specs, or an active OpenSpec change
- AND that document uses reference-style Markdown links or definitions
- WHEN `di-effect docs check content reference-labels` evaluates that document
- THEN generic ordinal keys such as `[ref-1]` MUST be reported before merge
- AND accepted keys MUST use the native Markdown policy prefix taxonomy as `<prefix>-<meaning>`
- AND generated decision projection code MUST emit semantic keys rather than ordinal fallback keys
- AND archived historical documents and negative proof fixtures MAY retain ordinal examples only as
  rejection or history evidence

#### Scenario: semantic reference label checks can audit archived records explicitly

- GIVEN a tracked Markdown document lives under an `archive` path segment
- AND a maintainer intentionally includes that archive path in a reference-label cleanup
- WHEN `di-effect docs check content reference-labels --include-archive <path>` runs
- THEN the checker MUST evaluate semantic visible link labels for that archived path
- AND it MUST report generic labels such as `source` or `reference`
- BUT default reference-label scans without `--include-archive` MUST continue to skip archived
  records
