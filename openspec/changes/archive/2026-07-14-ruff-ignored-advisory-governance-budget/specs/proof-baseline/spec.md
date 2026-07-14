# Delta for proof-baseline

---

## ADDED Requirements

### Requirement: Strict Ruff Ignored Advisory Budgets Remain No-Growth

The strict Ruff ignored-advisory audit MUST enforce configured total, rule, and path-root budgets.
When a governed source change exceeds a path-root allowance, maintainers MUST repair the diagnostic
in its canonical owner instead of raising the budget to admit the regression.

#### Scenario: governed source introduces one ignored advisory regression

- GIVEN `packages/di-effect-governance` is at its configured ignored-advisory path-root budget
- AND a source change adds one ignored Ruff diagnostic in that path root
- WHEN `di-effect repo check quality strict-audits --mode ruff-ignored-advisory` runs
- THEN the audit MUST fail with the exceeded path-root budget
- AND the maintainer MUST remove the new diagnostic from its canonical source without increasing a
  Ruff selector or budget

#### Scenario: source repair restores the configured proof baseline

- GIVEN a strict ignored-advisory path-root budget is exceeded by a newly introduced diagnostic
- WHEN the diagnostic is removed without changing budget configuration
- THEN the strict advisory audit MUST pass with no budget violations
- AND focused runtime tests MUST preserve the changed owner's behavior
