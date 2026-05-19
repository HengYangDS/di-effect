# proof-lane-execution Spec Delta

## ADDED Requirements

### Requirement: Promotion Readiness Runs Strict Quality Audit Gate

Promotion-readiness strict checks MUST include the same strict quality audit surface that protected
branch pre-push uses so Ruff, Markdown, mdformat, and Vale failures are visible before remote
publication starts.

#### Scenario: publication readiness catches full-profile strict quality failures

- GIVEN `di-effect repo autonomy promotion-readiness --stage publication --run-checks --strict` runs
- WHEN it builds the strict preflight gate graph
- THEN the graph MUST include `di-effect repo check quality strict-audits --cache`
- AND failed strict quality audit rows MUST include a failure class and remediation command

#### Scenario: strict quality audit remains read-only from readiness

- GIVEN promotion-readiness runs the strict quality audit gate
- WHEN the gate command evaluates the repository
- THEN promotion-readiness MUST treat it as a read-only check command
- AND generated-artifact repair, Markdown formatting, or Ruff fixes MUST remain explicit operator
  actions outside the readiness payload
