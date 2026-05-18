# Delta for control-plane-coordination

---

## MODIFIED Requirements

### Requirement: Handoff And Capsule Carriers Stay Bounded

Agent-facing continuation tooling MUST allow tracked resolution decisions to close stale small
design-prep slices when evidence shows the retained path would regress current command-plane,
runtime, or generated-artifact truth.

#### Scenario: stale small design-prep slices close through tracked decisions

- GIVEN a retained design-prep path is a stale tool/runtime guide, stale root test bootstrap
  candidate, or generated report
- WHEN the path is recorded in the design-prep resolution ledger with decision `rejected`
- THEN terminal accounting MUST convert that path to `closed_rejected`
- AND the default slice queue MUST exclude that path from active work
- AND the retained design-prep worktree MUST NOT be mutated
