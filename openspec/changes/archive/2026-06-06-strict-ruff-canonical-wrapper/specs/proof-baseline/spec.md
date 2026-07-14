# Delta for proof-baseline

---

## MODIFIED Requirements

### Requirement: Strict Ruff Modernization Respects Python 3.12 Epoch

Strict Ruff modernization MUST enforce Python 3.12-safe improvements without carrying retired
runtime floor parser or annotation compatibility paths in active policy helpers.

#### Scenario: strict Ruff audit uses the canonical Ruff wrapper

- GIVEN the strict Ruff audit runs as a proof-baseline gate
- WHEN it constructs the Ruff command
- THEN the audit MUST invoke the repository-owned Ruff quality wrapper rather than a bare `ruff`
  executable
- AND strict Ruff proof MUST inherit canonical Ruff runtime checks, version-drift advisories, and CI
  diagnostic formatting behavior
- AND the strict Ruff command MUST force configured excludes and write JSON diagnostics to a
  repository-local report artifact by default

#### Scenario: strict Ruff advisory audit records non-blocking debt

- GIVEN high-debt Ruff rules remain outside the blocking Ruff lane
- WHEN `di-effect repo check quality strict-audits --mode ruff-advisory` runs
- THEN the audit MUST use the canonical Ruff wrapper with policy-selected advisory selectors
- AND the command MUST collect diagnostics into a repository-local JSON report artifact
- AND the command MUST derive a deterministic repository-local JSON summary artifact from that
  report
- AND the summary MUST compare findings against policy-configured total, rule, and path-root budgets
- AND Ruff findings from that advisory rule set MUST be reported without failing the strict-audit
  lane when they remain within budget
- AND budget regressions MUST fail the strict-audit lane

### Requirement: Strict Audit Cache Fingerprints Are Worktree Portable

Strict-audit cache fingerprints for repository-owned inputs MUST be stable across linked worktrees
when file content, selected modes, configs, scopes, and external tool tokens are unchanged.

#### Scenario: strict Ruff report artifacts participate in cache reuse

- GIVEN a strict Ruff audit cache entry was computed with a requested JSON report output path
- WHEN the requested Ruff report output path changes
- THEN the strict-audit fingerprint MUST change
- AND a Ruff strict-audit cache hit MUST NOT skip Ruff execution when the requested report artifact
  is missing

#### Scenario: Ruff advisory report artifacts participate in cache reuse

- GIVEN a Ruff advisory audit cache entry was computed with requested advisory rules, requested JSON
  report and JSON summary output paths, and policy-configured advisory budgets
- WHEN the advisory rule set, report output path, summary output path, or advisory budget changes
- THEN the strict-audit fingerprint MUST change
- AND policy preflight and strict-audit cache hits MUST NOT skip Ruff advisory execution when the
  requested advisory report or summary artifact is missing
