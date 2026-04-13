# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Quality Inventory Coverage Resolves Through Canonical Proof Entry Points

The quality tooling inventory MUST converge to zero uncovered scripts by modeling coverage through
canonical policy steps, tracked justfile entrypoints, and compatibility wrappers that delegate to
already-covered proof lanes.

#### Scenario: compatibility wrapper delegates to canonical checks

- GIVEN a compatibility wrapper script delegates only to canonical proof checks
- WHEN the quality tooling inventory is regenerated
- THEN the wrapper MUST count as covered once all canonical targets are covered
- AND the inventory MUST not require an uncovered allowlist entry for that wrapper

#### Scenario: documented run entrypoint is published as a tracked proof lane

- GIVEN a tracked `scripts/run/` entrypoint is documented for operator use
- WHEN maintainers publish it through the tracked justfile surface
- THEN the quality tooling inventory MUST count that run entrypoint as covered
- AND uncovered run counts MUST converge to zero without exception groups
