# package-isolation Spec Delta

## ADDED Requirements

### Requirement: Python 3.12 Epoch Retires The Compatibility Package Boundary

After the Python 3.12 epoch switch, foundational runtime helpers MUST live under a concrete
non-compat package and the repository MUST NOT keep `di-effect-compat` as an active package,
dependency, or import target.

#### Scenario: foundation package owns migrated runtime helpers

- GIVEN runtime helper implementations are still required after the Python 3.12 epoch switch
- WHEN package imports are inspected
- THEN callers MUST import those helpers from the foundation package
- AND no active package MUST depend on `di-effect-compat`
- AND no active Python module MUST import `di_effect_compat`
