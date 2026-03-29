---
id: CHG-20260320-youtrack-runtime-native-and-cutover-unified-acceptance
status: accepted
owner: unassigned
date: 2026-03-20
summary: Complete W1/W2 by enabling YouTrack native runtime path and unifying cutover acceptance gates.
links:
  spec:
  decision:
ssot_refs: []
---

# YouTrack runtime native and cutover unified acceptance

---

## Summary

- Add `youtrack` as a provider-native runtime in `di_effect_tooling.workflow.runtime_provider`.
- Extend `run_agentic_workflow` with `youtrack` init/execution/commit builders.
- Upgrade `run_work_tracking_cutover_dry_run` into a unified acceptance chain:
  lock check + source/target provider acceptance + YouTrack channel PoC + state mirror + reconcile.

- Harden `work_tracking.tasks` state-load errors into structured metadata.
- Harden `run_work_tracking_state_mirror` to fail fast on adapter state-load errors.

---

## Why

- Single-master policy is `youtrack`; runtime fallback to `noop` for `youtrack` left W1 unfinished.
- W2 required one script-level acceptance chain with lock and adapter-mode gates plus mirror/reconcile evidence.
- Adapter errors needed structured, reportable categories for GitLab/YouTrack production hardening.

---

## Validation

- `python -m pytest --no-cov -q tests/unit/di_effect_tooling/test_runtime_provider.py tests/unit/scripts/test_run_agentic_workflow.py tests/unit/di_effect_tooling/test_work_tracking_tasks.py tests/unit/scripts/test_run_work_tracking_state_mirror.py tests/unit/scripts/test_run_work_tracking_cutover_dry_run.py tests/unit/scripts/test_run_work_tracking_master_switch_drill.py tests/unit/scripts/test_run_work_tracking_master_switch_snapshot.py tests/unit/scripts/test_run_work_tracking_ops_cycle.py tests/unit/scripts/test_run_work_tracking_provider.py tests/unit/scripts/test_run_work_tracking_daily_reconcile.py tests/unit/scripts/test_run_work_tracking_dual_track_reconcile.py`
- `python -m scripts.run.run_work_tracking_cutover_dry_run --profile agentic-team --stage plan --no-check-live --allow-reconcile-drift --mirror-dry-run --output-json var/artifacts/work_tracking/cutover_dry_run.w1w2.json`
- `python -m scripts.run.run_work_tracking_ops_cycle --run-id w1w2 --skip-stability-window --skip-master-switch-snapshot --output-json var/artifacts/work_tracking/ops_cycle/w1w2.latest.json --archive-dir var/artifacts/work_tracking/ops_cycle/archive --index-file var/artifacts/work_tracking/ops_cycle/index.ndjson`
- `python -m scripts.run.run_agentic_workflow --profile quick --policy-mode none --test-mode none --docs-mode none --mcp-profile agentic-team --work-provider youtrack --runtime-provider youtrack --allow-adapter-work-provider --allow-work-provider-unready --no-enforce-mcp-gates --no-commit-execute --evidence-tag w1w2_runtime_youtrack_commitplan`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- [packages/di-effect-tooling/src/di_effect_tooling/workflow/runtime_provider.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/runtime_provider.py)
- [packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks.py)
- [scripts/run/run_agentic_workflow.py](../../../../scripts/run/run_agentic_workflow.py)
- [scripts/run/run_work_tracking_cutover_dry_run.py](../../../../scripts/run/run_work_tracking_cutover_dry_run.py)
- [scripts/run/run_work_tracking_state_mirror.py](../../../../scripts/run/run_work_tracking_state_mirror.py)
- docs/local-first-decoupling-blueprint/bp-008-execution-wave-status-and-next-batch.md

---

## Spec Delta

- None (execution-path completion and governance hardening under existing local-first decoupling blueprint).

---

## Risks

- Medium: `youtrack` runtime path now executes provider-native commands; bad credentials can fail earlier in workflow runs.
- Medium: cutover acceptance now blocks on source/target provider gates and state-load errors, reducing permissive behavior.

---

## Rollback

- Remove `youtrack` from runtime provider allow-list and restore fallback-only behavior.
- Revert cutover bundle additions (`provider_acceptance_*`, `state_mirror`) to previous 3-step flow.
- Revert structured state-error metadata additions in task adapters and mirror gate logic.

---

## Migration Notes

- For local dry runs without exported env vars, use `--allow-work-provider-unready` in `run_agentic_workflow`.
- Keep `.config/env/tools/.env.tools.local` synchronized when running strict readiness cutover checks.
- Existing callers of `run_work_tracking_cutover_dry_run` remain compatible; new mirror flags are optional.

---

## Evidence

- [var/artifacts/work_tracking/cutover_dry_run.w1w2.json](../../../../var/artifacts/work_tracking/cutover_dry_run.w1w2.json)
- [var/artifacts/work_tracking/ops_cycle/w1w2.latest.json](../../../../var/artifacts/work_tracking/ops_cycle/w1w2.latest.json)
- [var/artifacts/work_tracking/state_mirror.youtrack_runtime_plan.json](../../../../var/artifacts/work_tracking/state_mirror.youtrack_runtime_plan.json)
