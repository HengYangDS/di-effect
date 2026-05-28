# Delta for Document Lifecycle

---

## MODIFIED Requirements

### Requirement: CLI Inventory Sync Preserves Authored Content

Generated CLI inventory synchronization MUST update only the designated generated block in the
runbook surface, and governed Markdown surfaces MUST avoid dead Markdown links for non-tracked local
or runtime paths while preserving semantic visible link labels across live records.

#### Scenario: agent guide contract reuses semantic link-label policy

- GIVEN a live rules or agent entrypoint document loaded by `di-effect control-plane check guide`
- AND the document uses a visible Markdown link label that the native Markdown policy classifies as
  generic, such as `source` or `reference`
- WHEN the agent guide contract check evaluates the document
- THEN it MUST report the generic link label as a rule-interface issue
- AND it MUST derive the disallowed labels from `.config/tooling/repo/doc_native_markdown.toml`
- AND it MUST reuse the existing semantic reference-label validation runtime rather than adding a
  second rules-specific parser
