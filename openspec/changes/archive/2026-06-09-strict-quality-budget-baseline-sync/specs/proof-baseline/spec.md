## MODIFIED Requirements

### Requirement: Strict Ruff Modernization Respects Python 3.12 Epoch

Strict Ruff modernization MUST enforce Python 3.12-safe improvements without carrying retired
runtime floor parser or annotation compatibility paths in active policy helpers.

#### Scenario: ignored-selector advisory baseline tests track policy budgets

- GIVEN `.config/tooling/repo/lint_gates.toml` declares Ruff ignored-selector advisory budgets
- WHEN lint-gate policy loader tests assert sampled ignored-advisory budget values
- THEN those assertions MUST match the current policy-configured total, rule, and path-root budgets
- AND ordinary Ruff advisory budget assertions MUST remain distinct from ignored-selector advisory
  budget assertions
- AND protected branch publication MUST run changed tests before accepting the strict-audit baseline
