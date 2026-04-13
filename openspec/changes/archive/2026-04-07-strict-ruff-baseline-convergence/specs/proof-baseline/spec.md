# Delta for proof-baseline

______________________________________________________________________

## ADDED Requirements

### Requirement: Strict Ruff Baseline Refresh Uses The Canonical Audit Surface

The repository MUST converge tracked strict Ruff baseline drift through the
canonical strict-audit refresh surface and MUST keep the strict audit lane green
after the refreshed baseline is written.

#### Scenario: strict Ruff refresh updates only the live baseline payload

- GIVEN the strict audit lane reports drift for
  `rules/lint/baselines/ruff-strict-baseline.json`
- WHEN a maintainer runs
  `python -m scripts.run.run_quality_strict_audits --refresh-baselines`
- THEN the tracked strict Ruff baseline MUST be rewritten from the live strict
  audit result
- AND unrelated strict baseline artifacts MUST remain unchanged when their live
  payloads do not change

#### Scenario: refreshed strict audit lane verifies cleanly

- GIVEN the strict Ruff baseline has been refreshed through the canonical audit
  command
- WHEN `python -m scripts.run.run_quality_strict_audits` reruns
- THEN the strict audit lane MUST pass
- AND maintainers MUST NOT need unrelated repository-wide style cleanup just to
  close the baseline refresh
