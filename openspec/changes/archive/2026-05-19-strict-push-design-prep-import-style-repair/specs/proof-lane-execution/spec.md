# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Strict Push Import Style Uses Direct Module Namespace Imports

Strict push proof lanes MUST bind module namespaces with direct full-module imports when a local
alias represents a module namespace, while reserving `from ... import ...` forms for symbols or
allowed relative same-package imports.

#### Scenario: strict push import-style repair preserves aliases

- GIVEN a changed test or repo surface imports a module namespace for monkeypatching or CLI
  invocation
- WHEN strict branch publication evaluates import-style governance
- THEN the module namespace MUST be imported with its full module path
- AND any existing local alias MAY be preserved when callers depend on that alias

#### Scenario: transition readiness test binds CLI module namespace

- GIVEN a changed transition-readiness test imports the readiness CLI module namespace for direct
  invocation or monkeypatching
- WHEN strict branch publication evaluates import-style governance
- THEN the test MUST bind that namespace with
  `import di_effect_tooling.repo.transition_packs.readiness.cli as readiness_cli`
- AND it MUST NOT bind that namespace through
  `from di_effect_tooling.repo.transition_packs.readiness import cli as readiness_cli`

#### Scenario: design-prep tests bind concrete module namespaces

- GIVEN a changed design-prep test imports a concrete design-prep module namespace for direct calls
  or monkeypatching
- WHEN strict branch publication evaluates import-style governance
- THEN the test MUST bind that namespace through the concrete full module path
- AND it MUST NOT bind that namespace through the parent `design_prep` package projection
