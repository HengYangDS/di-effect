# Delta for Document Lifecycle

______________________________________________________________________

## MODIFIED Requirements

### Requirement: CLI Inventory Sync Preserves Authored Content

Generated CLI inventory synchronization MUST update only the designated generated block in the
runbook surface, and governed docs MUST avoid dead Markdown links for non-tracked local or runtime
paths.

#### Scenario: governed docs render non-tracked local and runtime paths as literals

- GIVEN a governed document mentions a local-only `.ai/...` path or a runtime artifact path under
  `var/`
- AND the repository does not track a live target at that location
- WHEN maintainers normalize the document
- THEN the path MUST be rendered as a literal code reference instead of a Markdown link
- AND tracked repository targets MAY remain Markdown links
