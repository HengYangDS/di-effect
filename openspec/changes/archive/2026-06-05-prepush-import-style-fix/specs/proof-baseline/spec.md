## MODIFIED Requirements

### Requirement: Module Namespace Imports Use Concrete Module Paths

Proof lanes MUST reject imports that bind a module namespace by importing the submodule through its
parent package, including in tests and repository-governed support code.

#### Scenario: policy contract tests bind concrete module namespaces directly

- GIVEN a policy contract test needs to patch or call helper functions on a concrete module
  namespace
- WHEN the test imports that module namespace
- THEN it MUST use `import package.subpackage.module as local_name`
- AND it MUST NOT use `from package.subpackage import module as local_name`
