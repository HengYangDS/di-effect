# Package Isolation Specification

---

## Purpose

Package shape, package boundaries, and isolated dependency contracts.

---

## Requirements

### Requirement: Package Isolation

Each package under `packages/` MUST be independently installable
with its own `pyproject.toml` and explicit dependency declarations.

#### Scenario: Standalone install

- GIVEN a package `di-effect-core`
- WHEN installed in an empty virtualenv via `pip install .`
- THEN the installation succeeds without requiring sibling packages
