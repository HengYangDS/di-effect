# Change: python312-epoch-active-state

---

## Why

The Python 3.12 package floor, terminal upper bound, foundation package boundary, Pydantic 2
runtime, and design-prep terminal closure are already tracked. The remaining continuation surface
still reports `ready-for-epoch-switch`, so agents repeatedly reopen an epoch switch that has no
remaining blockers.

## What Changes

- Promote Python 3.12 readiness from `ready-for-epoch-switch` to `active` when all activation
  blockers are closed and design-prep deferred evidence is empty.
- Make the global execution capsule select a post-LTS target-topology continuation after the epoch
  is active instead of looping on the completed switch.
- Keep provider execution, Rust hot-path runtime, and target backend support deferred until separate
  governed changes implement and prove them.

## Capabilities

### Modified Capabilities

- `runtime-readiness`: subject=python312-active-epoch; reuse=extend; change=readiness must expose an
  active Python 3.12 epoch state once blockers and deferred evidence are closed
- `agent-surface-contracts`: subject=python312-active-continuation; reuse=extend; change=execution
  capsules must move past completed epoch switching toward governed post-LTS target topology work

## Non-Goals

- Implementing Rust hot-path execution.
- Enabling target backend/provider execution.
- Deleting the locked design-prep worktree.
- Adding compatibility wrappers, aliases, or deprecated forwarding surfaces.
