# Delta for Quality

---

## ADDED Requirements

### Requirement: Changed-Only Hook Batches Respect Stable Package Boundaries

Changed-only Python hook execution MUST batch targets by a stable package boundary when it cannot safely run on exact file arguments alone.

#### Scenario: Hook run spans multiple package files

- GIVEN a changed-only hook invocation with Python files from multiple packages
- WHEN target batches are computed
- THEN the batcher MUST group the files by `packages/<name>` boundaries
- AND the hook runtime avoids oversized single-process analysis graphs

### Requirement: Artifact Path Defaults Use Shared Repository Contracts

Governed autonomy and opportunity workflows MUST use shared artifact-path defaults instead of ad hoc tracked literals.

#### Scenario: Policy inspects a migrated script

- GIVEN a script covered by the artifact-path defaults policy
- WHEN the policy gate scans its tracked defaults
- THEN the script MUST resolve artifact paths through the shared defaults contract
- AND tracked `var/artifacts/...` literals are reported as violations
