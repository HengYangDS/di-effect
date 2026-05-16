# Delta for proof-lane-execution

---

## ADDED Requirements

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
