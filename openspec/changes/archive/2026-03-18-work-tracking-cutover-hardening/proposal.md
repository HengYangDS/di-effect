---
id: CHG-20260318-work-tracking-cutover-hardening
status: accepted
owner: unassigned
date: 2026-03-18
summary: Harden YouTrack cutover gates, adapter fallbacks, and reconciliation alignment.
links:
  spec: openspec/specs/README.md#agentic-oriented
  decision:
ssot_refs: []
---

# Work tracking: cutover hardening and gate alignment

---

## Summary

- Add fallback wiring to derive `DI_EFFECT_YOUTRACK_TOKEN` and `DI_EFFECT_YOUTRACK_URL`
  from `YOUTRACK_MCP_AUTH_HEADER` and `YOUTRACK_MCP_URL` in lock-check, PoC, and reconcile flows.

- Add YouTrack adapter query fallback from tag-filter query to project query with marker-based filtering.
- Remove hard dependency on YouTrack tag entity mutation for create/update/transition payloads.
- Add metadata-based fallback parsing for `status/scope/priority` from issue descriptions.
- Align changed scripts with CLI config wiring and Python 3.6 typing compatibility.
- Harden `work_tracking/tasks.py` dynamic-callable typing and safe integer parsing to satisfy mypy gates.
- Refactor `run_agentic_workflow.py` runtime command construction into provider-based builders
  (`init/execution/commit`) to improve future runtime-provider pluggability.

- Add a minimal non-`decp2` runtime prototype (`noop`) behind runtime-provider contracts while
  preserving existing fallback/default behavior.

- Upgrade `gitlab` from fallback-only runtime selection to a real runtime provider adapter
  (`init/execution/commit` builders) using existing provider-agnostic scripts and evidence outputs.

- Add runtime-provider coverage tests for unknown-capability fallback, unsupported init/execution
  semantics, missing builder signaling, and summary/runtime-metrics field completeness.

- Add reconcile archiver script (`run_work_tracking_daily_reconcile`) to produce timestamped snapshots, stable latest output,
  and NDJSON history index for scheduler integration.

- Add `--allow-reconcile-drift` mode to cutover dry-run bundle so drift-only reconcile failures
  can be reported as `pass_with_drift` during short migration dual-track windows.

- Add provider state mirror script to plan/apply source->target task alignment
  (`scripts/run/run_work_tracking_state_mirror.py`) with MCP auth/url fallback support.

- Fix `run_work_tracking_state_mirror` env overlay scope so `--env-file` values apply to
  write operations (`create/update/transition`) and not only to state reads.

- Add OpenSpec/SpecFact toolchain probe script
  (`scripts/run/run_spec_toolchain_probe.py`) with local-first command fallback
  (`openspec(.cmd)` -> `npx.cmd @fission-ai/openspec`) and explicit allowed exit-code support.

- Switch work-tracking control-plane policy to YouTrack single-master:
  `.config/tooling/repo/work_tracking.toml` now sets `defaults.provider=youtrack`,
  `control_plane.single_master=youtrack`, and adapter-only providers to
  `gitlab,decp2`.

- Refactor provider contract gate to derive expected adapter provider from current
  single-master policy (remove hardcoded `gitlab->youtrack` assumption).

- Refactor cutover-stage rollout provider lane to resolve master provider and MCP
  profile dynamically from policy (`youtrack->agentic-team`, `gitlab->agentic-team-gitlab`).

- Add stability-window gate script (`scripts/run/run_work_tracking_stability_window.py`)
  to evaluate latest reconcile snapshots with explicit
  `required_runs + max_allowed_drift + status/exit_code` criteria.

- Wire optional stability-window gate into policy runtime:
  `run_policy` now supports `DI_EFFECT_POLICY_WORK_TRACKING_STABILITY_WINDOW=true`
  and related env controls to run `run_work_tracking_stability_window` as a
  first-class policy step.

- Wire optional stability-window gate into cutover stage orchestration:
  `run_cutover_stage_rollout` now supports
  `DI_EFFECT_CUTOVER_STAGE_STABILITY_WINDOW=true` and related env controls to
  execute `stability-window gate` inside `operational_closeout`.

- Publish stability-gate environment defaults in tools env example so policy
  and cutover-stage stability checks can be enabled without ad-hoc variables.

- Add master-switch drill orchestrator
  (`scripts/run/run_work_tracking_master_switch_drill.py`) to run forward +
  rollback verification in one report, with optional pre/post cutover dry-run
  bundle hooks.

- Wire optional master-switch drill gate into policy runtime:
  `run_policy` now supports `DI_EFFECT_POLICY_WORK_TRACKING_MASTER_SWITCH=true`
  and related env controls to execute
  `run_work_tracking_master_switch_drill` as a first-class policy step.

- Add runbook and blueprint execution guidance for P2/P3 batches so stable-window
  operations and DocOS deep-governance cleanup are executed with one standard flow.

- Add unit coverage for cutover drift-allow semantics, state mirror planner/apply helpers,
  spec toolchain probe orchestration helpers, stability-window evaluation flow,
  and master-switch drill forward/rollback sequencing.

- Regenerate related inventories/completions/docs artifacts required by policy gates.

---

## Why

- Local-first cutover must remain runnable when `.env` placeholders are not yet replaced.
- YouTrack local instances may reject tag query/tag mutation semantics; marker-based behavior is required for portability.
- Policy gates must stay green under strict readiness and reconcile enforcement.

---

## Impacted Modules

- [packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks.py)
- [scripts/checks/check_work_tracking_control_plane_lock.py](../../../../scripts/checks/check_work_tracking_control_plane_lock.py)
- [scripts/run/run_work_tracking_dual_track_reconcile.py](../../../../scripts/run/run_work_tracking_dual_track_reconcile.py)
- [scripts/run/run_work_tracking_daily_reconcile.py](../../../../scripts/run/run_work_tracking_daily_reconcile.py)
- [scripts/run/run_work_tracking_stability_window.py](../../../../scripts/run/run_work_tracking_stability_window.py)
- [scripts/run/run_work_tracking_master_switch_drill.py](../../../../scripts/run/run_work_tracking_master_switch_drill.py)
- [scripts/run/run_work_tracking_cutover_dry_run.py](../../../../scripts/run/run_work_tracking_cutover_dry_run.py)
- [scripts/run/run_work_tracking_state_mirror.py](../../../../scripts/run/run_work_tracking_state_mirror.py)
- [scripts/run/run_spec_toolchain_probe.py](../../../../scripts/run/run_spec_toolchain_probe.py)
- [scripts/checks/check_work_tracking_provider_contract.py](../../../../scripts/checks/check_work_tracking_provider_contract.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [scripts/run/policy/constants.py](../../../../scripts/run/policy/constants.py)
- [scripts/maintenance/run_cutover_stage_rollout.py](../../../../scripts/maintenance/run_cutover_stage_rollout.py)
- [.config/env/tools/.env.tools.example](../../../../.config/env/tools/.env.tools.example)
- [scripts/run/run_youtrack_channel_poc.py](../../../../scripts/run/run_youtrack_channel_poc.py)
- [scripts/run/run_agentic_workflow.py](../../../../scripts/run/run_agentic_workflow.py)
- [packages/di-effect-tooling/src/di_effect_tooling/workflow/runtime_provider.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/runtime_provider.py)
- [.config/tooling/repo/work_tracking.toml](../../../../.config/tooling/repo/work_tracking.toml)
- [tests/unit/scripts/test_run_agentic_workflow.py](../../../../tests/unit/scripts/test_run_agentic_workflow.py)
- [tests/unit/scripts/test_run_work_tracking_daily_reconcile.py](../../../../tests/unit/scripts/test_run_work_tracking_daily_reconcile.py)
- [tests/unit/scripts/test_run_work_tracking_stability_window.py](../../../../tests/unit/scripts/test_run_work_tracking_stability_window.py)
- [tests/unit/scripts/test_run_work_tracking_master_switch_drill.py](../../../../tests/unit/scripts/test_run_work_tracking_master_switch_drill.py)
- [tests/unit/scripts/test_run_work_tracking_cutover_dry_run.py](../../../../tests/unit/scripts/test_run_work_tracking_cutover_dry_run.py)
- [tests/unit/scripts/test_run_work_tracking_state_mirror.py](../../../../tests/unit/scripts/test_run_work_tracking_state_mirror.py)
- [tests/unit/di_effect_cli/test_run_policy.py](../../../../tests/unit/di_effect_cli/test_run_policy.py)
- [tests/unit/scripts/test_run_cutover_stage_rollout.py](../../../../tests/unit/scripts/test_run_cutover_stage_rollout.py)
- [tests/unit/scripts/test_run_spec_toolchain_probe.py](../../../../tests/unit/scripts/test_run_spec_toolchain_probe.py)
- [tests/unit/di_effect_tooling/test_runtime_provider.py](../../../../tests/unit/di_effect_tooling/test_runtime_provider.py)
- docs/local-first-decoupling-blueprint/
- [docs/guides/reference/spec-workflow.md](../../../../docs/guides/reference/spec-workflow.md)
- [docs/planning/cutover/co-010-openspec-inventory-and-cutover-matrix.md](../../../../docs/planning/cutover/co-010-openspec-inventory-and-cutover-matrix.md)
- docs/ssot/guides/reference/runbooks/08_MAINTENANCE_AND_SYNC.md
- [docs/\_generated/](../../../../docs/_generated)
- [var/artifacts/work_tracking/](../../../../var/artifacts/work_tracking)

---

## Spec Delta

- [OpenSpec agentic-oriented spec group](../../../specs/README.md#agentic-oriented)

---

## Risks

- Medium: fallback logic could mask env misconfiguration if diagnostics are ignored.
- Medium: metadata parsing depends on deterministic description format.
- Low: dynamic import path for legacy control-plane v2 adapter callables may fail earlier if module paths change.

---

## Validation

- python -m scripts.run.run_work_tracking_dual_track_reconcile --source-provider decp2 --target-provider youtrack --env-file .config/env/tools/.env.tools.local --max-diffs 200 --output-json var/artifacts/work_tracking/dual_track_reconcile.live.json
- python -m scripts.run.run_work_tracking_cutover_dry_run --profile agentic-team --stage plan --source-provider decp2 --target-provider youtrack --env-file .config/env/tools/.env.tools.local --check-live --strict-readiness --continue-on-failure --output-json var/artifacts/work_tracking/cutover_dry_run.live.json
- python -m scripts.run.run_work_tracking_cutover_dry_run --profile agentic-team --stage edit --source-provider decp2 --target-provider youtrack --env-file .config/env/tools/.env.tools.local --check-live --strict-readiness --continue-on-failure --output-json var/artifacts/work_tracking/cutover_dry_run.edit.live.json
- python -m scripts.run.run_work_tracking_cutover_dry_run --profile agentic-team --stage validate --source-provider decp2 --target-provider youtrack --env-file .config/env/tools/.env.tools.local --check-live --strict-readiness --continue-on-failure --output-json var/artifacts/work_tracking/cutover_dry_run.validate.live.json
- python -m scripts.run.run_work_tracking_cutover_dry_run --profile agentic-team --stage release --source-provider decp2 --target-provider youtrack --env-file .config/env/tools/.env.tools.local --check-live --strict-readiness --continue-on-failure --output-json var/artifacts/work_tracking/cutover_dry_run.release.live.json
- python -m scripts.run.run_work_tracking_cutover_dry_run --profile agentic-team --stage plan --source-provider decp2 --target-provider youtrack --env-file .config/env/tools/.env.tools.local --check-live --strict-readiness --allow-reconcile-drift --continue-on-failure --output-json var/artifacts/work_tracking/cutover_dry_run.p1p6.plan.json
- python -m scripts.run.run_work_tracking_cutover_dry_run --profile agentic-team --stage edit --source-provider decp2 --target-provider youtrack --env-file .config/env/tools/.env.tools.local --check-live --strict-readiness --allow-reconcile-drift --continue-on-failure --output-json var/artifacts/work_tracking/cutover_dry_run.p1p6.edit.json
- python -m scripts.run.run_work_tracking_cutover_dry_run --profile agentic-team --stage validate --source-provider decp2 --target-provider youtrack --env-file .config/env/tools/.env.tools.local --check-live --strict-readiness --allow-reconcile-drift --continue-on-failure --output-json var/artifacts/work_tracking/cutover_dry_run.p1p6.validate.json
- python -m scripts.run.run_work_tracking_cutover_dry_run --profile agentic-team --stage release --source-provider decp2 --target-provider youtrack --env-file .config/env/tools/.env.tools.local --check-live --strict-readiness --allow-reconcile-drift --continue-on-failure --output-json var/artifacts/work_tracking/cutover_dry_run.p1p6.release.json
- python -m scripts.run.run_work_tracking_state_mirror --source-provider youtrack --target-provider gitlab --env-file .config/env/tools/.env.tools.local --report-json var/artifacts/work_tracking/state_mirror.youtrack_to_gitlab.dryrun.p1p6.json
- python -m scripts.run.run_work_tracking_state_mirror --source-provider youtrack --target-provider gitlab --env-file .config/env/tools/.env.tools.local --apply --report-json var/artifacts/work_tracking/state_mirror.youtrack_to_gitlab.apply.p1p6.json
- python -m scripts.run.run_work_tracking_daily_reconcile --source-provider gitlab --target-provider youtrack --allow-drift --env-file .config/env/tools/.env.tools.local --run-id p1p6 --archive-dir var/artifacts/work_tracking/daily_reconcile/p1p6/archive --latest-output-json var/artifacts/work_tracking/daily_reconcile/p1p6/latest.json --index-file var/artifacts/work_tracking/daily_reconcile/p1p6/index.ndjson
- python -m scripts.run.run_work_tracking_stability_window --source-provider youtrack --target-provider gitlab --required-runs 1 --max-allowed-drift 0 --run-daily-reconcile --daily-allow-drift --env-file .config/env/tools/.env.tools.local --run-id p2p3 --daily-index-file var/artifacts/work_tracking/daily_reconcile/switch_youtrack/index.ndjson --daily-archive-dir var/artifacts/work_tracking/daily_reconcile/switch_youtrack/archive --daily-latest-output-json var/artifacts/work_tracking/daily_reconcile/switch_youtrack/latest.json --output-json var/artifacts/work_tracking/stability_window/switch_youtrack/latest.json --archive-dir var/artifacts/work_tracking/stability_window/switch_youtrack/archive --report-index-file var/artifacts/work_tracking/stability_window/switch_youtrack/index.ndjson
- python -m scripts.run.run_work_tracking_master_switch_drill --primary-provider youtrack --secondary-provider gitlab --env-file .config/env/tools/.env.tools.local --allow-drift --continue-on-failure --output-json var/artifacts/work_tracking/master_switch_drill.switch_youtrack.json
- python -m scripts.run.run_spec_toolchain_probe --report-json var/artifacts/openspec/spec_toolchain_probe.p1p6.json
- python -m pytest -q --no-cov tests/unit/scripts/test_run_work_tracking_cutover_dry_run.py tests/unit/scripts/test_run_work_tracking_state_mirror.py tests/unit/scripts/test_run_spec_toolchain_probe.py
- python -m pytest -q --no-cov tests/unit/scripts/test_run_work_tracking_master_switch_drill.py
- python -m pytest -q --no-cov tests/unit/scripts/test_run_work_tracking_stability_window.py
- python -m ruff check scripts/run/run_work_tracking_cutover_dry_run.py scripts/run/run_work_tracking_state_mirror.py scripts/run/run_spec_toolchain_probe.py tests/unit/scripts/test_run_work_tracking_cutover_dry_run.py tests/unit/scripts/test_run_work_tracking_state_mirror.py tests/unit/scripts/test_run_spec_toolchain_probe.py
- python -m scripts.run.run_policy --mode fast --changed-only
- python -m scripts.run.run_policy --mode full
- python -m scripts.run.run_agentic_workflow --profile quick --policy-mode none --test-mode none --docs-mode none --work-provider gitlab --runtime-provider gitlab --mcp-profile agentic-team-gitlab --allow-work-provider-unready --no-enforce-mcp-gates --evidence-tag gitlab-runtime-poc --verbose-output
- python -m mypy packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks.py
- python -m pydoclint.main --config pyproject.toml packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks.py
- python -m pytest -q --no-cov tests/unit/scripts/test_run_agentic_workflow.py
- python -m pytest -q --no-cov tests/unit/scripts/test_run_work_tracking_daily_reconcile.py
- python -m pytest -q --no-cov tests/unit/di_effect_tooling/test_runtime_provider.py

---

## Rollback

- Revert this change set and restore previous gate behavior.

---

## Migration Notes

- No data migration is required.
- Existing YouTrack issues are compatible; task metadata is read from markers/description when tags are absent.

---

## Evidence

- Live artifacts are written under `var/artifacts/work_tracking/`.
- P1~P6 rollout artifacts include:

  - `var/artifacts/openspec/spec_toolchain_probe.p1p6.json`
  - [var/artifacts/work_tracking/cutover_dry_run.p1p6.plan.json](../../../../var/artifacts/work_tracking/cutover_dry_run.p1p6.plan.json)
  - [var/artifacts/work_tracking/cutover_dry_run.p1p6.edit.json](../../../../var/artifacts/work_tracking/cutover_dry_run.p1p6.edit.json)
  - [var/artifacts/work_tracking/cutover_dry_run.p1p6.validate.json](../../../../var/artifacts/work_tracking/cutover_dry_run.p1p6.validate.json)
  - [var/artifacts/work_tracking/cutover_dry_run.p1p6.release.json](../../../../var/artifacts/work_tracking/cutover_dry_run.p1p6.release.json)
  - [var/artifacts/work_tracking/state_mirror.youtrack_to_gitlab.dryrun.p1p6.json](../../../../var/artifacts/work_tracking/state_mirror.youtrack_to_gitlab.dryrun.p1p6.json)
  - [var/artifacts/work_tracking/state_mirror.youtrack_to_gitlab.apply.p1p6.json](../../../../var/artifacts/work_tracking/state_mirror.youtrack_to_gitlab.apply.p1p6.json)
  - [var/artifacts/work_tracking/daily_reconcile/p1p6/latest.json](../../../../var/artifacts/work_tracking/daily_reconcile/p1p6/latest.json)
  - [var/artifacts/skills/opportunity_tasks.p1p6.json](../../../../var/artifacts/skills/opportunity_tasks.p1p6.json)
  - [var/artifacts/refactor/opportunity_tasks.p1p6.json](../../../../var/artifacts/refactor/opportunity_tasks.p1p6.json)
  - `var/artifacts/specfact/drift_sync.p1p6.json`

- Policy evidence is captured by `python -m scripts.run.run_policy --mode fast --changed-only` and
  `python -m scripts.run.run_policy --mode full`.
