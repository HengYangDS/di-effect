# Proposal: Non-Destructive Single-Writer Leases

---

## Why

The current shared-checkout guard treats another local agent app-server process in the same checkout
as a hard writer conflict. That is too coarse: a second chat can be read-only, idle, or diagnostic,
yet the process-table check makes it look equivalent to a mutating writer. The result is an operator
experience that feels like the system expects sessions to be stopped.

Single-writer safety should protect writes, not punish process existence. The repository already has
local task leases; writer isolation should use those leases as the authority boundary and keep
process discovery as diagnostics only.

---

## What Changes

In scope:

- Make active control-plane task leases the single-writer conflict source for one checkout root.
- Keep process-table agent-session discovery read-only and diagnostic.
- Allow multiple app-server/chat processes in one checkout when no conflicting active writer lease
  exists.
- Keep stale lease takeover explicit and non-destructive to processes.
- Update DEC/runbook guidance so operators close or migrate sessions rather than stopping them by
  force.

Out of scope:

- Introducing distributed cross-machine locking.
- Removing the one-active-lease-per-task contract.
- Changing GitLab projection or task closeout semantics.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=worktree-single-writer-leases; reuse=extend; change=single writer
  validation MUST use non-stale control-plane writer leases as the blocking authority and treat
  same-checkout process discovery as diagnostic-only; facet:lifecycle=validation,runtime;
  facet:surface=cli,docs; facet:execution=host; facet:consumer=agent,human;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Evidence Plan

- Unit coverage for same-checkout process diagnostics no longer causing writer failure.
- Unit coverage for active writer lease conflicts and stale lease non-conflicts.
- CLI policy check coverage for lease-authority behavior.
- OpenSpec, worktree, policy, and DEC artifact checks before local closeout.
