# document-lifecycle Spec Delta

## ADDED Requirements

### Requirement: Decision Graph Evidence Path Classification

Decision graph and decision staleness automation MUST classify evidence paths from explicit ledger
evidence cells rather than from historical ledger narration.

#### Scenario: Historical authority-delta links are not current evidence paths

- GIVEN an ADR or DEC `Decision Change Ledger` row contains repository-local path links in the
  `Authority Delta`, `Impact`, or other non-evidence cells
- AND the row `Evidence` cell points to current proof, body, registry, generated artifact, or review
  evidence
- WHEN generated decision graph or decision staleness automation derives evidence paths
- THEN it MUST derive evidence path edges from ledger `Evidence` cells only
- AND it MUST NOT treat non-evidence ledger cell links as evidence edges, stale evidence, or missing
  path references
- AND it MUST preserve the authored ledger history without rewriting historical rows

#### Scenario: Evidence-cell path links remain governed evidence

- GIVEN an ADR or DEC `Decision Change Ledger` `Evidence` cell contains a repository-local path link
- WHEN generated decision graph or decision staleness automation derives evidence paths
- THEN it MUST keep that path as a governed evidence edge
- AND decision staleness MUST still report that edge when the target path is missing
