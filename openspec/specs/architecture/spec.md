# Architecture Specification

---

## Purpose

Core architectural constraints for the di-effect monorepo: layer boundaries,
dependency direction, type system invariants, and modeling toolchain.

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

### Requirement: Architecture Modeling

The system SHALL use LikeC4 as the single architecture modeling tool
with Mermaid export for documentation.

#### Scenario: Model validation

- GIVEN a `.c4` model file under `tools/likec4/models/`
- WHEN the LikeC4 CLI validates the model
- THEN no errors are reported

### Requirement: Package Isolation

Each package under `packages/` MUST be independently installable
with its own `pyproject.toml` and explicit dependency declarations.

#### Scenario: Standalone install

- GIVEN a package `di-effect-core`
- WHEN installed in an empty virtualenv via `pip install .`
- THEN the installation succeeds without requiring sibling packages

### Requirement: Temporal Maintenance Scripts Respect Layer Boundaries

Temporal maintenance entrypoints MUST avoid static imports that violate the repository's enforced layer direction.

#### Scenario: Maintenance script needs a governance or orchestration helper

- GIVEN a Temporal maintenance command that depends on a helper outside its allowed static import boundary
- WHEN the script resolves that dependency
- THEN it MUST do so through the approved runtime-loading path or local fallback
- AND the architecture gate MUST not detect a static cross-layer import violation

#### Scenario: Integration env constants remain policy-compliant

- GIVEN an integration constants module used by Temporal maintenance workflows
- WHEN it resolves tracked env defaults
- THEN it MUST use the runtime tooling lookup instead of hard-coded cross-layer literals
- AND existing runtime behavior remains intact
