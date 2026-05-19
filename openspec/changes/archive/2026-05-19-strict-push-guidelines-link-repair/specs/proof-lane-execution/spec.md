# proof-lane-execution Spec Delta

## ADDED Requirements

### Requirement: Promotion Readiness Runs Full Policy Gate

Promotion-readiness strict checks MUST include the same full policy profile that protected branch
pre-push uses so documentation governance, repository policy, and other full-profile failures are
visible before remote publication starts.

#### Scenario: publication readiness catches full policy failures

- GIVEN `di-effect repo autonomy promotion-readiness --stage publication --run-checks --strict` runs
- WHEN it builds the strict preflight gate graph
- THEN the graph MUST include `di-effect policy run --mode full`
- AND failed full policy rows MUST include a failure class and remediation command

#### Scenario: full policy gate remains read-only from readiness

- GIVEN promotion-readiness runs the full policy gate
- WHEN the gate command evaluates the repository
- THEN promotion-readiness MUST treat it as a read-only check command
- AND link repairs, generated-artifact repair, or policy implementation fixes MUST remain explicit
  operator actions outside the readiness payload
