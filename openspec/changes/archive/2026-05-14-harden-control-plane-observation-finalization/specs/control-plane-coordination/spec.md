# Spec

---

## ADDED Requirements

### Requirement: Coordination Lifecycle Events Are Transition-Idempotent

The local-first control-plane runtime MUST append durable coordination lifecycle events only when a
lifecycle fact transitions, not merely because a derived coordination action is re-projected or
reopened with the same claim identity.

#### Scenario: same reclaimable claim reopens without duplicate event

- GIVEN a persisted coordination action is inactive
- AND the record already has `claimed_reclaimable=true`
- AND the record has a `claimed_by_agent_id`, `claimed_ts`, and `claim_reclaimable_observed_ts`
- WHEN the same action key reappears with the same `claimed_by_agent_id` and `claimed_ts`
- THEN the runtime MUST preserve the original `claim_reclaimable_observed_ts`
- AND it MUST NOT append another `coordination.reclaimable` event

#### Scenario: new reclaimable claim still emits an event

- GIVEN a persisted coordination action was previously reclaimable for one claim identity
- WHEN the action reappears with a different `claimed_ts` or claim owner
- THEN the runtime MUST treat the claim as a new lifecycle transition
- AND it MUST append one `coordination.reclaimable` event

### Requirement: Observation Finalization Acknowledges Post-Sync Events

Control-plane commands that finalize the selected agent observation after local runtime mutation MUST
acknowledge the latest event marker after view synchronization has completed.

#### Scenario: view sync emits lifecycle rows after the initial acknowledgement

- GIVEN a control-plane command acknowledges the selected agent
- AND view synchronization appends coordination lifecycle events
- WHEN observation finalization completes
- THEN the selected agent heartbeat MUST acknowledge the latest post-sync event marker
- AND final view refresh MUST run without emitting another lifecycle-event pass

#### Scenario: observe returns current after derived sync

- GIVEN an agent runs `di-effect control-plane observe`
- WHEN the observe command synchronizes derived coordination views
- THEN the command MUST return an agent view with `observation_state=current`
- AND immediately polling `di-effect control-plane sync-state` MUST NOT report
  `selected-agent-unread` solely from lifecycle rows emitted by the observe command itself
