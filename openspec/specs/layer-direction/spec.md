# Layer Direction Specification

---

## Purpose

Static layer direction and allowed dependency edges.

---

## Requirements

### Requirement: Five-Layer Architecture

The system MUST enforce a strict five-layer dependency order:
`core → stdlib → data → tooling → cli`.

#### Scenario: Import boundary violation

- GIVEN a module in `di-effect-core`
- WHEN it attempts to import from `di-effect-tooling`
- THEN the import-boundary check MUST fail
- AND the CI pipeline blocks the merge

#### Scenario: Valid cross-layer import

- GIVEN a module in `di-effect-cli`
- WHEN it imports from `di-effect-core`
- THEN the import-boundary check passes
