# Proposal: Harden skill opportunity local-first control plane

---

## Why

The skill-opportunity runtime now already defaults to `control_plane`, auto-resolves local provider
readiness, and treats GitLab/YouTrack as optional adapters. OpenSpec still lags behind that behavior
in the coordination, provider-boundary, proof-lane, and schedule capabilities.

That gap is risky for two reasons:

- future work can accidentally reintroduce hosted-tracker requirements into pure-local flows
- opportunity sync and Temporal operations now have fail-soft and health-reporting behavior that is
  implemented but not yet governed

This change records the local-first contract explicitly: pure local execution must work first, and
hosted trackers participate only when an operator asks for them or when they are used as adapters.

---

## What Changes

In scope:

- modify `control-plane-coordination` so repo policy defaults both `provider` and `single_master` to
  `control_plane`, keeps hosted trackers adapter-only, and aligns the default MCP profile with
  `agentic-memory`
- add `provider-boundaries` requirements for GitLab/YouTrack markdown description normalization into
  the shared task contract and for fail-soft `state_error_*` metadata on adapter bootstrap failures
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

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=repo-local work tracking MUST default pure-local execution to
  `control_plane` as the single master and align its default MCP profile to `agentic-memory`;
  facet:lifecycle=coordination,runtime; facet:surface=policy,cli; facet:authority=repo-local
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

---

## Impact

- Affected code/tests:

  - [`.config/tooling/repo/work_tracking.toml`][ref-1]
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/work_tracking/policy.py`
    ([source][ref-2])
  - [`packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks`][ref-3]
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/skill` `sync.py`
    ([source][ref-4])
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/skill` `sync.py`
    ([source][ref-5])
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/refactor`
    `sync/command.py` ([source][ref-6])
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/`][ref-7]
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/learning` `tune.py`
    ([source][ref-8])
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules` `__main__.py`
    ([source][ref-9])
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime`
    `single_agent/runtime.py` ([source][ref-10])
  - `packages/di-effect-orchestration/src/di_effect_orchestration/workers/temporal`
    ([source][ref-11])
  - [`tests/unit/di_effect_tooling/repo/work_tracking/test_policy.py`][ref-12]
  - [`tests/unit/di_effect_tooling/test_work_tracking_task_routing.py`][ref-13]
  - [`tests/unit/di_effect_tooling/repo/opportunity/cli/test_skill_sync.py`][ref-14]
  - [`tests/unit/di_effect_tooling/repo/opportunity/cli/test_refactor_sync.py`][ref-15]
  - [`tests/unit/di_effect_tooling/repo/opportunity/`][ref-16]
  - [`tests/unit/di_effect_tooling/repo/opportunity/cli/test_learning_tune.py`][ref-17]
  - [`tests/unit/di_effect_tooling/repo/temporal_runtime/schedules/`][ref-18]

- `tests/unit/di_effect_tooling/repo/autonomy/runtime/single_agent/test_entrypoint.py`
  ([source][ref-19])
- Interfaces, migrations, or operational risks:

  - hosted tracker credentials may still be absent during local execution, so the governed behavior
    must stay fail-soft for state loading and fail-closed for `--apply`
  - local-first auto resolution changes operator expectations, so reports must preserve requested
    provider, resolved provider, and resolution reason to keep selection auditable

[ref-1]: ../../../../.config/tooling/repo/work_tracking.toml
[ref-10]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/single_agent/runtime.py
[ref-11]: ../../../../packages/di-effect-orchestration/src/di_effect_orchestration/workers/temporal/
[ref-12]: ../../../../tests/unit/di_effect_tooling/repo/work_tracking/test_policy.py
[ref-13]: ../../../../tests/unit/di_effect_tooling/test_work_tracking_task_routing.py
[ref-14]: ../../../../tests/unit/di_effect_tooling/repo/opportunity/cli/test_skill_sync.py
[ref-15]: ../../../../tests/unit/di_effect_tooling/repo/opportunity/cli/test_refactor_sync.py
[ref-16]: ../../../../tests/unit/di_effect_tooling/repo/opportunity/
[ref-17]: ../../../../tests/unit/di_effect_tooling/repo/opportunity/cli/test_learning_tune.py
[ref-18]: ../../../../tests/unit/di_effect_tooling/repo/temporal_runtime/schedules/
[ref-19]: ../../../../tests/unit/di_effect_tooling/repo/autonomy/runtime/single_agent/test_entrypoint.py
[ref-2]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/work_tracking/policy.py
[ref-3]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks
[ref-4]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/skill/sync.py
[ref-5]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/skill/sync.py
[ref-6]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/refactor/sync/command.py
[ref-7]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/
[ref-8]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/learning/tune.py
[ref-9]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules/__main__.py
