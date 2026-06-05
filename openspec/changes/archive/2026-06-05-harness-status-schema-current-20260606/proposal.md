# Change: Harness Status Schema Current

---

## Why

The agent harness status report implementation emits schema version 7, while the formal
`agent-surface-contracts` specification still contains older status-report schema assertions for
versions 4, 5, and 6. OpenSpec is current contract text, not a changelog; contradictory schema
requirements weaken the evidence chain.

## What Changes

- Converge all agent harness status-report schema-version assertions in the formal spec to version
  7\.
- Add a focused test that fails when stale harness status schema-version mentions remain in the
  formal spec.
- Keep this as a spec/test convergence slice; no runtime payload shape changes.

## Non-Goals

- Do not change the status report payload shape.
- Do not add a generated spec rewrite surface.
