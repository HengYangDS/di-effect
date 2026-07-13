# Tasks: Integration Mutation Signing Isolation

---

## Status

- State: in-progress
- Progress: 5/6 completed
- Last Updated: 2026-07-13

---

## Change Preparation

- [x] 0.1 Confirm the closeout failure is caused by global `commit.gpgsign=true` during internal
  replay.
- [x] 0.2 Route the invariant to `control-plane-coordination` and author the delta contract.

---

## Implementation

- [x] 1.1 Add focused failing tests for hook-isolated signing and preserve the ordinary-command
  boundary.
- [x] 1.2 Apply the process-local signing override only to the existing internal mutation seam.

---

## Validation

- [x] 2.1 Run focused lifecycle and integration command-shape tests.
- [ ] 2.2 Re-run local task closeout with `commit.gpgsign=true`, then record strict OpenSpec and
  closeout evidence.
