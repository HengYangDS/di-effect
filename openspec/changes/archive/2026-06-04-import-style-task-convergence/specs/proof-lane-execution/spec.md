## MODIFIED Requirements

### Requirement: Strict Push Import Style Uses Direct Module Namespace Imports

Strict push proof lanes MUST bind module namespaces with direct full-module imports when a local
alias represents a module namespace, while reserving `from ... import ...` forms for symbols or
allowed relative same-package imports.

#### Scenario: task-convergence tests bind awareness module namespaces directly

- GIVEN a changed task-convergence test imports the awareness task-report module namespace for
  direct calls
- WHEN strict branch publication evaluates import-style governance
- THEN the test MUST bind that namespace with
  `import di_effect_cli.control_plane.state.analysis.awareness._task_reports as _task_reports`
- AND it MUST NOT bind that namespace through
  `from di_effect_cli.control_plane.state.analysis.awareness import _task_reports`

### Requirement: Strict Push Convergence Shape Avoids Private Passthrough Helpers

Strict push proof lanes MUST keep changed convergence-sensitive surfaces free of private helpers
that only forward to canonical callables without adding policy, validation, or payload behavior.

#### Scenario: completion claims call canonical ref helpers directly

- GIVEN a changed completion-claims projection needs to test whether a local task branch ref exists
- WHEN strict branch publication evaluates convergence-shape governance
- THEN the projection MUST call the canonical `git_ref_exists` helper directly
- AND it MUST NOT retain a private helper that only forwards to that canonical callable
