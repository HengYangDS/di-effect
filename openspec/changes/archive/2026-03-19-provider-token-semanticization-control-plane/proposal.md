---
id: CHG-20260319-provider-token-semanticization-control-plane
status: accepted
owner: unassigned
date: 2026-03-19
summary: Replace active `decp2` provider/runtime token usage with semantic `control_plane` naming across policy, workflow codepaths, and tests.
links:
  spec:
  decision:
ssot_refs: []
---

# Provider Token Semanticization To Control Plane

---

## Summary

- Replaced active provider/runtime token `decp2` with `control_plane` in:
  `.config/tooling/repo/work_tracking.toml`, work-tracking/runtime provider modules, and workflow/bootstrap scripts.

- Updated corresponding unit tests and assertions to match semanticized provider token.
- Synchronized local-first blueprint active docs to avoid stale token references in current-state and execution-wave narratives.

---

## Why

- Remove legacy legacy-control-plane-shaped identifiers from active execution surfaces.
- Align naming with local-first decoupling target and provider-agnostic control-plane architecture.
- Reduce operator confusion between historical terms and currently supported runtime/task adapter contracts.

---

## Validation

- `python -m pytest --no-cov -q tests/unit/di_effect_tooling/test_runtime_provider.py tests/unit/di_effect_tooling/test_work_tracking_policy.py tests/unit/di_effect_tooling/test_work_tracking_provider.py tests/unit/di_effect_tooling/test_work_tracking_tasks.py tests/unit/scripts/test_check_work_tracking_provider_contract.py tests/unit/scripts/test_run_agentic_workflow.py tests/unit/scripts/test_run_work_tracking_daily_reconcile.py tests/unit/scripts/test_run_work_tracking_provider.py tests/unit/scripts/test_run_youtrack_channel_poc.py tests/unit/scripts/test_sync_refactor_opportunity_tasks.py tests/unit/scripts/test_sync_skill_evolution_tasks.py tests/unit/scripts/test_bootstrap_agentic_team_workspace.py`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- [.config/tooling/repo/work_tracking.toml](../../../../.config/tooling/repo/work_tracking.toml)
- [packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks.py)
- [packages/di-effect-tooling/src/di_effect_tooling/workflow/runtime_provider.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/runtime_provider.py)
- [scripts/ops/bootstrap_agentic_team_workspace.py](../../../../scripts/ops/bootstrap_agentic_team_workspace.py)
- [scripts/run/run_agentic_workflow.py](../../../../scripts/run/run_agentic_workflow.py)
- [scripts/run/run_work_tracking_provider.py](../../../../scripts/run/run_work_tracking_provider.py)
- [tests/unit/di_effect_tooling/test\_\*.py](../../../../tests/unit/di_effect_tooling)
- [tests/unit/scripts/test\_\*.py](../../../../tests/unit/scripts)
- docs/local-first-decoupling-blueprint/\*.md

---

## Spec Delta

- None (naming semanticization and contract-aligned test refresh).

---

## Risks

- Medium-low: external automation still passing `decp2` as explicit provider/runtime token will fail until updated to `control_plane`.

---

## Rollback

- Revert this commit and rerun policy/doc/test gates.

---

## Migration Notes

- Active provider/runtime CLI values are now `control_plane`, `gitlab`, `youtrack`, and `noop` (runtime).
- Local-first operational docs now describe control-plane adapters with semantic token names.

---

## Evidence

- [var/reports/compliance/\*](../../../../var/reports/compliance)
- [var/artifacts/autonomy/process_lifecycle_audit.json](../../../../var/artifacts/autonomy/process_lifecycle_audit.json)
