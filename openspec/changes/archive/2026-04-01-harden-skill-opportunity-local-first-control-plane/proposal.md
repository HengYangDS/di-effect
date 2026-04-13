# Proposal: Harden skill opportunity local-first control plane

______________________________________________________________________

## Why

The skill-opportunity runtime now already defaults to `control_plane`, auto-resolves local
provider readiness, and treats GitLab/YouTrack as optional adapters. OpenSpec still lags behind
that behavior in the coordination, provider-boundary, proof-lane, and schedule capabilities.

That gap is risky for two reasons:

- future work can accidentally reintroduce hosted-tracker requirements into pure-local flows
- opportunity sync and Temporal operations now have fail-soft and health-reporting behavior that
  is implemented but not yet governed

This change records the local-first contract explicitly: pure local execution must work first, and
hosted trackers participate only when an operator asks for them or when they are used as adapters.

______________________________________________________________________

## What Changes

In scope:

- modify `control-plane-coordination` so repo policy defaults both `provider` and `single_master`
  to `control_plane`, keeps hosted trackers adapter-only, and aligns the default MCP profile with
  `agentic-memory`
- add `provider-boundaries` requirements for GitLab/YouTrack markdown description normalization
  into the shared task contract and for fail-soft `state_error_*` metadata on adapter bootstrap
  failures
- modify `proof-lane-execution` so opportunity sync auto-selects ready local `control_plane`,
  preserves explicit provider overrides, downgrades unsafe apply requests to dry-run, refreshes
  drifting open tasks instead of duplicating them, and verifies fresh discovery/sync artifacts in
  the learning bundle
- add `schedule-maintenance` requirements so Temporal schedule summary, doctor, and eligible job
  metadata surface skill-discovery health

Out of scope:

- removing GitLab or YouTrack adapters from the repository
- changing the shared control-plane task contract beyond the normalized fields already emitted by
  the current runtime
- redefining catchup-window semantics or unrelated Temporal schedule behavior

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=repo-local work tracking MUST default pure-local execution
  to `control_plane` as the single master and align its default MCP profile to
  `agentic-memory`; facet:lifecycle=coordination,runtime; facet:surface=policy,cli;
  facet:authority=repo-local
- `provider-boundaries`: change=GitLab and YouTrack adapters MUST project shared task-contract
  fields from generated markdown descriptions and fail soft with neutral state metadata when
  bootstrap is unavailable; facet:lifecycle=projection,runtime; facet:surface=adapter,cli;
  facet:authority=repo-local
- `proof-lane-execution`: change=opportunity sync MUST prefer ready local `control_plane`, keep
  explicit overrides explicit, reuse existing open tasks through refresh, downgrade degraded apply
  requests to dry-run, and verify fresh learning artifacts; facet:lifecycle=runtime,validation;
  facet:surface=cli,artifact; facet:authority=repo-local
- `schedule-maintenance`: change=Temporal schedule maintenance MUST expose skill-discovery health
  through command summaries, doctor issues, and eligible job metadata; facet:lifecycle=runtime,ops;
  facet:surface=cli,ui; facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - [`.config/tooling/repo/work_tracking.toml`](../../../../.config/tooling/repo/work_tracking.toml)
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/work_tracking_policy.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/work_tracking_policy.py)
  - [`packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks.py)
  - [`scripts/maintenance/opportunity_sync_provider.py`](../../../scripts/maintenance/opportunity_sync_provider.py)
  - [`scripts/maintenance/sync_skill_evolution_tasks.py`](../../../../scripts/maintenance/sync_skill_evolution_tasks.py)
  - [`scripts/maintenance/sync_refactor_opportunity_tasks.py`](../../../../scripts/maintenance/sync_refactor_opportunity_tasks.py)
  - [`scripts/maintenance/skill_opportunity_runtime.py`](../../../../scripts/maintenance/skill_opportunity_runtime.py)
  - [`scripts/maintenance/run_opportunity_learning_tune.py`](../../../../scripts/maintenance/run_opportunity_learning_tune.py)
  - [`scripts/maintenance/manage_temporal_schedules.py`](../../../../scripts/maintenance/manage_temporal_schedules.py)
  - [`scripts/maintenance/run_single_agent_orchestrator.py`](../../../../scripts/maintenance/run_single_agent_orchestrator.py)
  - [`packages/di-effect-orchestration/src/di_effect_orchestration/temporal_autonomy.py`](../../../../packages/di-effect-orchestration/src/di_effect_orchestration/temporal_autonomy.py)
  - [`tests/unit/di_effect_tooling/test_work_tracking_policy.py`](../../../../tests/unit/di_effect_tooling/test_work_tracking_policy.py)
  - [`tests/unit/di_effect_tooling/test_work_tracking_tasks.py`](../../../../tests/unit/di_effect_tooling/test_work_tracking_tasks.py)
  - [`tests/unit/scripts/test_sync_skill_evolution_tasks.py`](../../../../tests/unit/scripts/test_sync_skill_evolution_tasks.py)
  - [`tests/unit/scripts/test_sync_refactor_opportunity_tasks.py`](../../../../tests/unit/scripts/test_sync_refactor_opportunity_tasks.py)
  - [`tests/unit/scripts/test_skill_opportunity_runtime.py`](../../../../tests/unit/scripts/test_skill_opportunity_runtime.py)
  - [`tests/unit/scripts/test_run_opportunity_learning_tune.py`](../../../../tests/unit/scripts/test_run_opportunity_learning_tune.py)
  - [`tests/unit/scripts/test_manage_temporal_schedules.py`](../../../../tests/unit/scripts/test_manage_temporal_schedules.py)
  - [`tests/unit/scripts/test_run_single_agent_orchestrator.py`](../../../../tests/unit/scripts/test_run_single_agent_orchestrator.py)

- Interfaces, migrations, or operational risks:

  - hosted tracker credentials may still be absent during local execution, so the governed
    behavior must stay fail-soft for state loading and fail-closed for `--apply`
  - local-first auto resolution changes operator expectations, so reports must preserve requested
    provider, resolved provider, and resolution reason to keep selection auditable
