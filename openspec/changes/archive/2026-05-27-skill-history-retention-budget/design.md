# Design

---

## Decision

Reuse the existing skill opportunity artifact history directory, but make it bounded:

- `SKILLS_HISTORY_MAX_SNAPSHOTS = 20` is the local retention budget.
- `write_history_snapshot(..., max_snapshots=...)` can prune old same-stem snapshots after writing
  the new snapshot.
- `skill-scan` passes the budget for `opportunities_*.json` snapshots.
- Evidence mining reads only the most recent opportunity snapshots instead of recursively reading
  all historical skill artifacts.

## Boundary

This keeps history as ignored local evidence, not tracked truth. The current
`var/artifacts/skills/opportunities.json` and `.md` outputs remain the latest report. Historical
snapshots are only a bounded evidence input for self-evolution, not a routing registry and not a
durable audit store.

Pruning is same-stem only. A skill opportunity scan may remove old `opportunities_*.json` snapshots,
but it does not delete other artifact families or external evidence files.

## Why Not Add A Query Store

The observed problem is bounded retention, not missing query expressiveness. The current history
surface is small and append-like; adding a database would create another authority before the
existing local artifact loop has a measured random-access, join, or long-window analytics need.

## Parser Choice

This change does not alter JSON parsing. Faster JSON implementations remain an optional helper-path
optimization only after profiling shows parser CPU is the bottleneck.
