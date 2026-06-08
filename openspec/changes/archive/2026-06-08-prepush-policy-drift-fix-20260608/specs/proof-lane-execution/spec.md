## MODIFIED Requirements

### Requirement: Strict Push Import Style Uses Direct Module Namespace Imports

Strict push proof lanes MUST bind module namespaces with direct full-module imports when a local
alias represents a module namespace, while reserving `from ... import ...` forms for symbols or
allowed relative same-package imports.

#### Scenario: strict push test imports bind reported module namespaces directly

- GIVEN full pre-push import-style governance reports a test module namespace imported through a
  parent package projection
- WHEN the test still needs that namespace alias for direct calls or monkeypatching
- THEN the test MUST bind the namespace with a direct full-module import
- AND the existing local alias MAY be preserved when callers depend on that alias

### Requirement: Promotion Readiness Runs Full Policy Gate

Promotion-readiness strict checks MUST include the same full policy profile that protected branch
pre-push uses so documentation governance, repository policy, and other full-profile failures are
visible before remote publication starts.

#### Scenario: protected publication blocks import-style drift before remote mutation

- GIVEN maintainer publication runs protected branch pre-push before updating remote branches
- AND full policy reports import-style drift in changed or governed tests
- WHEN the publication attempt evaluates local gates
- THEN the push MUST fail before remote mutation
- AND the repair MUST preserve runtime behavior while using direct full-module namespace imports
