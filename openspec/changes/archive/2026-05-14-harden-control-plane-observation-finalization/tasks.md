# Tasks: Harden control-plane observation finalization

---

## Status

- State: implemented
- Progress: 6/6 completed
- Last Updated: 2026-05-14

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm the repeated `selected-agent-unread` closeout blocker came from derived
  coordination lifecycle rows, not from missing force flags.
- [x] 0.2 Keep real unread peer work fail-closed instead of weakening mutation gates globally.

---

## Implementation

- [x] 1.1 Suppress duplicate `coordination.reclaimable` rows when the same claim identity reopens.
- [x] 1.2 Preserve the original reclaimable observation marker for same-claim reopens.
- [x] 1.3 Re-acknowledge observation after view sync and refresh final views without another event
  emission pass.

---

## Validation

- [x] 2.1 Add focused unit coverage for lifecycle compaction and post-sync finalization.
