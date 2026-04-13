# Delta for Document Lifecycle

______________________________________________________________________

## ADDED Requirements

### Requirement: Tracked Generated Docs Must Stay Commit-Stable

Tracked generated Markdown documents and generated status summaries in governed docs MUST store only
commit-stable provenance fields.

#### Scenario: tracked generated view omits render-time metadata

- GIVEN a tracked generated Markdown view under `docs/`
- WHEN the repository refreshes that view for commit
- THEN the stored Markdown MUST NOT embed render-time dates or timestamps
- AND any volatile provenance MUST stay in runtime or state artifacts instead of the committed doc

#### Scenario: tracked status summary renders retained report identity

- GIVEN a governed document contains a generated status auto block
- WHEN the repository refreshes that block for commit
- THEN the stored summary MUST include only retained evidence fields such as status, end time,
  report commit, and report dirty state
- AND it MUST NOT embed the checkout's current Git `HEAD` or any equivalent self-referential value

#### Scenario: freshness comparison stays outside the stored artifact

- GIVEN an operator wants to know whether retained test evidence matches the checkout under review
- WHEN that comparison is made
- THEN the comparison MAY happen at render time or review time
- AND the tracked governed document itself MUST remain stable after commit

### Requirement: Oversized Architecture Guides Split On Semantic Boundaries

Governed architecture guides that split into companion documents MUST preserve the original
entrypoint and MUST refresh dependent navigation surfaces together.

#### Scenario: compilation and runtime concerns are split into companion guides

- GIVEN a governed architecture guide mixes compilation/cache content with runtime lifecycle
  diagnostics
- WHEN maintainers split the guide into companion documents
- THEN the original path MUST remain the entrypoint for its topic family
- AND the new companion document MUST carry its own metadata and reading order
- AND registry, index, and appendix references MUST refresh in the same change
