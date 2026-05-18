# Proposal: extend-agentic-longrun-resume-context

---

## Why

The long-run checkpoint can now be written, but a resuming agent still needs a direct low-token way
to read the latest checkpoint and recover the active phase without rehydrating a chat transcript or
opening the full JSON by hand.

---

## What Changes

In scope:

- Add a read-only resume mode to `di-effect repo autonomy longrun`.
- Load a checkpoint from `--resume-from` and emit the same compact summary or full JSON.
- Preserve the existing write mode for normal checkpoint materialization.
- Add tests for read-only resume behavior.

Out of scope:

- Executing the resumed next action.
- Locking, scheduling, leases, or provider persistence.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=agentic-longrun-execution; reuse=extend; change=Long-run
  checkpoints must expose a read-only resume surface so resuming agents can recover the active
  phase, next action, and evidence refs without relying on provider chat history;
  facet:lifecycle=runtime; facet:surface=cli,schema

---

## Impact

- Affected code/tests:

  - `di_effect_tooling.repo.autonomy.longrun.*`
  - long-run focused tests
  - `docs/operations/agentic-workspace.md`

- Interfaces, migrations, or operational risks:

  - Additive CLI option only.
  - Read-only resume mode performs no writes.
