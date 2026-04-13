# Delta for proof-lane-execution

______________________________________________________________________

## ADDED Requirements

### Requirement: Opportunity Learning Bundle Tunes Skill And Refactor Lanes

The proof lane MUST run opportunity learning through one bundled orchestration that tunes both skill and refactor lanes, prepares refactor sync policy inputs, and records refactor causality evidence before the unattended run is summarized.

#### Scenario: Autonomous evolve includes bundled refactor learning and sync preparation

- GIVEN `autonomous_evolve.py` builds unattended sync steps
- WHEN the operator enables opportunity learning in the proof lane
- THEN the step list MUST include refactor opportunity weight tuning and refactor sync-policy tuning before `sync_refactor_opportunity_tasks`
- AND the refactor sync command MUST honor the shared policy artifact path and canary limits derived from the learning profile

#### Scenario: Temporal learning schedules invoke the shared bundle runner

- GIVEN `manage_temporal_schedules.py` builds the `learning-tune` command
- WHEN the schedule is materialized for unattended execution
- THEN it MUST invoke `scripts.maintenance.run_opportunity_learning_tune`
- AND the bundle runner MUST execute both skill and refactor tuning commands with the selected profile

#### Scenario: Autonomous evolve summary includes refactor causality evidence

- GIVEN a proof-lane cycle runs refactor tuning and refactor opportunity discovery
- WHEN the cycle writes its evidence summary
- THEN the summary MUST include the refactor causality report payload and report path
- AND the refactor causality report MUST compare weight drift and ranking drift across the before/after snapshots
