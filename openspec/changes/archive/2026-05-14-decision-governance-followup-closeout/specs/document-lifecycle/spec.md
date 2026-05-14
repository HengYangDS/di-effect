# Delta for Document Lifecycle

---

## MODIFIED Requirements

### Requirement: Decision Record Automation

ADR and DEC governance MUST derive navigational decision artifacts from primary records, MUST keep
decision update mechanics under one authoring command surface, and MUST keep documentation quality
checks read-only unless a check explicitly operates on derived artifacts.

#### Scenario: changed decision semantic diffs are guarded

- GIVEN ADR or DEC primary records changed relative to a selected Git base ref or the latest local
  commit
- WHEN `di-effect docs check quality decision-version-guard` runs
- THEN review-date-only refreshes MAY pass without a ledger row
- AND new primary records MUST start at `Decision Version` `1.0` with a matching initial ledger row
- AND semantic version changes MUST advance body and frontmatter clocks together
- AND semantic version changes MUST prepend exactly one newest ledger row while preserving older
  ledger rows
- AND the default base resolution MUST inspect worktree diffs first, then the latest commit, before
  falling back to `HEAD`
- AND arbitrary ledger rewrites, version regressions, and split body/frontmatter clocks MUST fail

#### Scenario: generated decision graph stays derived

- GIVEN ADR and DEC primary records and implementation-link registries exist
- WHEN `di-effect docs check quality decision-artifacts --update-derived` runs
- THEN it MUST generate `docs/_generated/decision-graph.md`
- AND the graph MUST link records to supersession, decision references, implementation links,
  specification references, and evidence paths
- AND the graph MUST render an edge summary and edge inventory grouped by relationship type
- AND the graph MUST remain a derived projection rather than a primary authority source

#### Scenario: decision artifact families keep separate roles

- GIVEN ADR and DEC family artifacts exist
- WHEN decision artifact validation runs
- THEN README files MUST remain landing guides with generated family-summary blocks only
- AND README files MUST NOT contain generated index or dependency-map blocks
- AND record indexes MUST own generated record-list blocks
- AND dependency maps MUST own generated dependency-map blocks
- AND implementation-link registries MUST own authored forward links plus derived reverse links
- AND the generated graph MUST own cross-family traceability

#### Scenario: task closeout reports decision surface risk

- GIVEN local task closeout integrates a branch that touches ADR or DEC surfaces
- WHEN `di-effect repo task-branch closeout` completes locally
- THEN the closeout summary MUST report changed primary records, generated artifacts,
  implementation-link registries, governance docs, metadata artifacts, and ledger events
- AND the summary MUST classify risk labels from the changed decision-surface categories
- AND local closeout MUST NOT publish `task/*` or `integration/*` branches remotely
