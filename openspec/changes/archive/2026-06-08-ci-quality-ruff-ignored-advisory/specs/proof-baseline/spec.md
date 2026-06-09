## MODIFIED Requirements

### Requirement: Strict Ruff Modernization Respects Python 3.12 Epoch

Strict Ruff modernization MUST enforce Python 3.12-safe improvements without carrying retired
runtime floor parser or annotation compatibility paths in active policy helpers.

#### Scenario: strict Ruff ignored-selector advisory records hidden debt

- GIVEN Ruff selectors remain globally ignored in the strict Ruff profile
- WHEN `di-effect repo check quality strict-audits --mode ruff-ignored-advisory` runs
- THEN the audit MUST invoke the repository-owned Ruff wrapper with policy-selected ignored
  selectors
- AND the command MUST clear the configured Ruff ignore list through a Ruff-native inline config
  override
- AND the command MUST collect diagnostics into a repository-local JSON report artifact
- AND the command MUST derive a deterministic repository-local JSON summary artifact from that
  report
- AND the summary MUST compare findings against policy-configured total, rule, and path-root budgets
- AND Ruff findings from that ignored-selector rule set MUST be reported without failing the
  strict-audit lane when they remain within budget
- AND budget regressions MUST fail the strict-audit lane
