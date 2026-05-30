## MODIFIED Requirements

### Requirement: CLI Inventory Sync Preserves Authored Content

Generated CLI inventory synchronization MUST update only the designated generated block in the
runbook surface, and governed Markdown surfaces MUST avoid dead Markdown links for non-tracked local
or runtime paths while preserving semantic visible link labels and semantic reference keys across
live records.

#### Scenario: generic provenance prefixes do not replace semantic link roles

- GIVEN a live governed Markdown document labels a linked or path-like target with a generic
  provenance prefix such as `source:` or `reference:`
- WHEN `di-effect docs check content reference-labels` evaluates that document
- THEN the checker MUST report the generic provenance label before merge
- AND the checker MUST derive the disallowed prefix labels from
  `.config/tooling/repo/doc_native_markdown.toml`
- AND ordinary prose that uses the same word without labeling a linked or path-like target MUST NOT
  be reported
- AND archived Markdown records MUST remain excluded unless explicitly included
