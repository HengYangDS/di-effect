# Delta for proof-baseline

---

## ADDED Requirements

### Requirement: Module Namespace Imports Use Concrete Module Paths

Proof lanes MUST reject imports that bind a module namespace by importing the submodule through its
parent package, including in tests and repository-governed support code.

#### Scenario: test binds a private module namespace

- GIVEN a test needs to patch or call a concrete module namespace
- WHEN the test imports that namespace
- THEN it MUST use `import package.subpackage.module as local_name`
- AND it MUST NOT use `from package.subpackage import module as local_name`
- AND symbol imports MAY continue to use `from package.module import Symbol`
