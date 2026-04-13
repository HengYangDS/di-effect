# Delta for repo-ontology-governance

______________________________________________________________________

## ADDED Requirements

### Requirement: Import Boundary Policies Bind To Typed Source Scopes

The repository MUST bind non-package static import boundary policy rows to RepoOS asset kinds,
surface roles, and typed source scope IDs so path prefixes remain storage coordinates instead of
semantic owners.

#### Scenario: Non-package source scope contract stays RepoOS-aligned

- GIVEN a boundary contract row for `tests/`, `examples/`, `scripts/`, or `tools/`
- WHEN repository policy loads that row
- THEN the row MUST declare a typed source scope ID with the correct RepoOS asset-kind prefix
- AND the declared source surface role MUST be valid for that asset kind in RepoOS

#### Scenario: Package direction does not duplicate source-scope metadata

- GIVEN a package-to-package static import edge
- WHEN repository policy evaluates the edge
- THEN the source assembly identity MUST resolve from the package assembly itself
- AND the repository MUST NOT duplicate that package direction in a second global layer matrix
