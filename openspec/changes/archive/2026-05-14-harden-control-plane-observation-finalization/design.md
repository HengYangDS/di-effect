# Design: Harden control-plane observation finalization

## Decision

Treat coordination lifecycle rows as transition evidence, not as a repeated projection snapshot.
The runtime may re-project the same active coordination action many times, but the Chronicle should
only receive another `coordination.reclaimable` row when the claim identity changes or reclaimability
first appears.

Observation finalization now has two phases:

1. Acknowledge the current snapshot and run normal view synchronization.
1. Acknowledge the post-sync snapshot and refresh views with coordination lifecycle emission
   disabled.

This keeps the command return state aligned with the durable event stream while avoiding another
event-emitting sync pass.

## Boundary

- The change stays inside the existing local-first control-plane runtime.
- The selected-agent mutation gate remains fail-closed for actual unread peer events, stale
  heartbeat state, and convergence drift.
- Provider projection and branch-role semantics are unchanged.

## Proof

- Unit tests cover same-claim reclaimable suppression, new-claim reclaimable emission, claim marker
  preservation, and post-sync observation acknowledgement.
- Runtime smoke verified that `control-plane observe` kept the Chronicle row count stable and
  returned the selected agent to `sync_state.current`.
