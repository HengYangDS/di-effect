# package-isolation Spec Delta

## ADDED Requirements

### Requirement: Python 3.12 Epoch Retires Forwarding Package Boundaries

After the Python 3.12 epoch switch, shared runtime helpers MUST live under their canonical owning
packages. The repository MUST NOT keep removed forwarding packages as active packages, dependencies,
or import targets.

#### Scenario: canonical packages own migrated runtime helpers

- GIVEN runtime helper implementations are still required after the Python 3.12 epoch switch
- WHEN package imports and package metadata are inspected
- THEN callers MUST import those helpers from their canonical owning package
- AND no active package MUST depend on removed forwarding packages
- AND no active Python module MUST import removed compatibility namespaces
- AND active package metadata MUST declare the terminal Python 3.12-3.14 support window rather than
  a removed-runtime compatibility range
