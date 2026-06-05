## MODIFIED Requirements

### Requirement: Decision Record Automation

ADR and DEC governance MUST derive navigational and machine-readable decision artifacts from primary
records and the tracked decision-family registry, MUST keep decision update mechanics under one
authoring command surface, and MUST keep documentation quality checks read-only unless a check
explicitly operates on derived artifacts.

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
