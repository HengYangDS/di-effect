# Change: promotion-readiness-proof-cache

## Why

Strict publication readiness now front-loads common push blockers, but the successful proof remains
only terminal output. The global execution capsule therefore keeps reporting a fail-closed
promotion-readiness block when it intentionally avoids running long checks. That creates repeated
local setup and strict-push backtracking even after an explicit proof already ran for the current
state.

## What Changes

- Extend `proof-lane-execution` (subject=promotion-readiness-proof, reuse=extend, change=record
  explicit bounded promotion-readiness proof evidence) so `repo autonomy promotion-readiness` can
  persist a latest proof only when explicitly requested with read-only checks.
- Extend `agent-surface-contracts` (subject=execution-capsule-promotion-readiness, reuse=extend,
  change=surface fresh or stale promotion-readiness proof refs in the global execution capsule)
  without making the capsule execute proof commands or write artifacts.
- Keep proof cache state local and bounded under the existing autonomy artifact namespace.

## Non-Goals

- Making `execution-capsule` run strict checks.
- Treating stale proof as readiness for a different HEAD, root, dirty state, or stage.
- Adding compatibility wrappers, aliases, or new current-LTS runtime backends.
