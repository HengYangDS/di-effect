# Proposal: Harden control-plane observation finalization

## Why

The control-plane Chronicle showed a recurring coordination failure: after an agent observed current
state, control-plane view synchronization could append derived `coordination.reclaimable` lifecycle
events, making the same agent immediately lagging again. In practice this made closeout and commit
preflight loop on `selected-agent-unread` even when the agent had just followed the returned
follow-up.

The deeper defect is not the presence of a mutation gate. The gate should remain fail-closed for
real unread peer work. The defect is that derived coordination lifecycle rows were not compacted as
state transitions, and observation finalization acknowledged the event stream before the derived
view sync had finished writing any lifecycle rows.

---

## What Changes

- Make coordination lifecycle emission transition-idempotent for reclaimable claims.
- Preserve the first `claim_reclaimable_observed_ts` when the same claim owner and `claimed_ts`
  reopens after an inactive/active projection bounce.
- Re-acknowledge the selected agent after control-plane view sync, then refresh board views without
  emitting another lifecycle-event pass.
- Extend focused unit coverage for duplicate reclaimable suppression and post-sync observation
  acknowledgement.

Out of scope:

- Weakening mutation gates for real unread peer activity.
- Changing lease ownership, task branch roles, or provider projection semantics.
- Retiring existing coordination lifecycle event types.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=control-plane-coordination; reuse=extend;
  change=coordination lifecycle events become transition-idempotent and observation finalization
  acknowledges post-sync lifecycle rows; facet:surface=cli; facet:lifecycle=runtime,archive;
  facet:authority=repo-local

---

## Impact

- `packages/di-effect-cli/src/di_effect_cli/control_plane/state/runtime/_coordination_projection.py`
- `packages/di-effect-cli/src/di_effect_cli/control_plane/state/runtime/_coordination_records.py`
- Path:

  ```text
  packages/di-effect-cli/src/di_effect_cli/control_plane/commands/operations/observation/command.py
  ```

- Path:

  ```text
  packages/di-effect-cli/src/di_effect_cli/control_plane/commands/commit/runtime/execution/apply.py
  ```

- `tests/unit/di_effect_cli/test_control_plane_coordination_runtime.py`
- `tests/unit/di_effect_cli/test_control_plane_observation_finalization.py`
