# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Strict Push Import Style Uses Direct Module Namespace Imports

Strict push proof lanes MUST bind module namespaces with direct full-module imports when a local
alias represents a module namespace, while reserving `from ... import ...` forms for symbols or
allowed relative same-package imports.

#### Scenario: transition readiness test binds CLI module namespace

- GIVEN a changed transition-readiness test imports the readiness CLI module namespace for direct
  invocation or monkeypatching
- WHEN strict branch publication evaluates import-style governance
- THEN the test MUST bind that namespace with
  `import di_effect_tooling.repo.transition_packs.readiness.cli as readiness_cli`
- AND it MUST NOT bind that namespace through
  `from di_effect_tooling.repo.transition_packs.readiness import cli as readiness_cli`
