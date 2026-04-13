# Delta for proof-lane-execution

______________________________________________________________________

## ADDED Requirements

### Requirement: Universal Gate Handoff Proof Routing Stays Surface-Specific

The repository MUST keep `handoff-recovery-contract` in the compiled universal gate scoped to
handoff-specific scripts and handoff report or artifact surfaces, and MUST keep those scopes
aligned with the agent-neutral handoff defaults.

#### Scenario: generic collaboration-runtime config does not select handoff proof

- GIVEN commit-stage universal-gate routing for `.config/tooling/agents/profiles/interactive.toml`
- WHEN the plan is compiled
- THEN the path MAY still resolve to `collaboration-runtime`
- AND the plan MUST NOT include `handoff-recovery-contract`

#### Scenario: generic proof-fabric script does not select handoff proof

- GIVEN commit-stage universal-gate routing for
  `scripts/checks/check_work_tracking_control_plane_lock.py`
- WHEN the plan is compiled
- THEN the path MUST resolve to `proof-fabric`
- AND the plan MUST NOT include `handoff-recovery-contract`

#### Scenario: handoff-specific surfaces still select handoff proof

- GIVEN commit-stage universal-gate routing for `scripts/checks/check_handoff_recovery_contract.py`
- OR a path under `var/reports/agent_session_handoffs/`
- OR a path under `var/artifacts/handoffs/`
- WHEN the plan is compiled
- THEN the plan MUST include `handoff-recovery-contract`
- AND stale coordination-runtime roots such as `var/tools/agents/` MUST NOT define handoff-proof
  scope
