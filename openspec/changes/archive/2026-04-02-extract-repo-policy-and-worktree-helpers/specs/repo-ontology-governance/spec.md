# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: RepoOS Contract Policy Loaders Reuse Shared Typed-Binding Helpers

RepoOS-aligned policy loaders MUST reuse one canonical helper layer for normalized string
extraction, typed asset-kind binding validation, and prefixed-id parsing so contract semantics do
not drift across policy surfaces.

#### Scenario: RepoOS policy loaders share one binding helper layer

- GIVEN action-profile, assembly-dependency, and import-boundary policy loaders
- WHEN those loaders validate RepoOS asset kinds, surface roles, and typed IDs
- THEN they MUST call the same shared helper layer for those invariants
- AND the accepted typed bindings MUST remain semantically equivalent across those loaders

#### Scenario: helper extraction preserves field-specific diagnostics

- GIVEN a RepoOS-aligned policy row fails validation after helper extraction
- WHEN the loader raises its diagnostic
- THEN the error MUST still identify the offending field
- AND strict validation semantics MUST NOT be weakened only to deduplicate helper logic
