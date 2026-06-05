# Delta for Document Lifecycle

---

## ADDED Requirements

### Requirement: Freshness Archive Governance

The system MUST evaluate documentation freshness against configured active document classes while
excluding historical archive records from active freshness findings.

#### Scenario: active docs are checked against configured freshness classes

- GIVEN `.config/tooling/docs/governance.toml` declares document classes with path patterns,
  metadata fields, and max-age budgets
- WHEN `di-effect docs check quality doc-freshness` scans active Markdown documents
- THEN matching documents MUST be checked for the configured metadata field
- AND missing required metadata or dates older than the configured budget MUST be reported

#### Scenario: historical docs do not create active freshness findings

- GIVEN a Markdown document lives under an `archive` path segment or declares `Status` as
  `Archived`, `Superseded`, or `Deprecated`
- WHEN the freshness runtime scans that document
- THEN the document MUST be treated as historical
- AND it MUST NOT emit an active freshness finding

#### Scenario: archive candidates are machine-readable

- GIVEN active freshness findings exist
- WHEN the freshness runtime runs with archive proposal output enabled
- THEN it MUST write a JSON archive-candidate report with selected count, candidate count, stale
  count, missing metadata count, and candidate rows

#### Scenario: planning archive queue gates current planning surfaces

- GIVEN planning archive candidate queue governance is checked
- WHEN `di-effect docs sync archive-candidate-queue` runs
- THEN it MUST validate the current planning index mapping and topic metadata
- AND it MUST run docs and policy gates before reporting the queue as pass
