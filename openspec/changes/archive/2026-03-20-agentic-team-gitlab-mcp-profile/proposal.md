---
id: CHG-20260320-agentic-team-gitlab-mcp-profile
status: accepted
owner: unassigned
date: 2026-03-20
summary: Add MCP profile `agentic-team-gitlab` to align GitLab work-provider workflows with profile contract.
links:
  spec:
  decision:
ssot_refs: []
---

# Agentic team gitlab MCP profile

---

## Summary

- Add `agentic-team-gitlab` profile in MCP assembly, extending `agentic-memory`.
- Bind `work_tracking=gitlab` for that profile and keep edit-stage gate behavior aligned with
  `agentic-team`.

- Include the new profile in `contract_profiles`.
- Add assembly/CLI/workflow tests to cover overlay loading, gate requirements, and provider/profile
  alignment.

- Update bootstrap help hints and workspace/blueprint docs with the new profile usage.
- Switch cutover stage rollout GitLab master mapping to `agentic-team-gitlab`
  to keep provider-bound profile semantics consistent.

- Extend cutover/master-switch/ops-cycle scripts to auto-resolve MCP profile by provider
  (`youtrack -> agentic-team`, `gitlab -> agentic-team-gitlab`) and remove hidden
  `agentic-team` hardcoding in GitLab lanes.

---

## Why

- `run_agentic_workflow` enforces `work_provider == MCP profile work_tracking provider`.
- Existing `agentic-team` is intentionally YouTrack-bound, causing expected mismatch when running
  GitLab provider flows.

- A dedicated GitLab variant removes mismatch without weakening contract checks.

---

## Validation

- `python -m di_effect_tooling.mcp validate-assembly --json`
- `python -m pytest tests/unit/di_effect_tooling/test_mcp_assembly.py tests/unit/di_effect_tooling/test_mcp_cli.py tests/unit/scripts/test_run_agentic_workflow.py --no-cov`
- `python -m scripts.run.run_agentic_workflow --profile quick --policy-mode none --test-mode none --docs-mode none --mcp-profile agentic-team-gitlab --work-provider gitlab --runtime-provider gitlab --allow-adapter-work-provider --allow-work-provider-unready --no-enforce-mcp-gates --no-commit-execute --evidence-tag w3_gitlab_profile_match`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- [.config/tooling/mcp/assembly.toml](../../../../.config/tooling/mcp/assembly.toml)
- [tests/unit/di_effect_tooling/test_mcp_assembly.py](../../../../tests/unit/di_effect_tooling/test_mcp_assembly.py)
- [tests/unit/di_effect_tooling/test_mcp_cli.py](../../../../tests/unit/di_effect_tooling/test_mcp_cli.py)
- [tests/unit/scripts/test_run_agentic_workflow.py](../../../../tests/unit/scripts/test_run_agentic_workflow.py)
- [scripts/maintenance/run_cutover_stage_rollout.py](../../../../scripts/maintenance/run_cutover_stage_rollout.py)
- [tests/unit/scripts/test_run_cutover_stage_rollout.py](../../../../tests/unit/scripts/test_run_cutover_stage_rollout.py)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/work_tracking_policy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/work_tracking_policy.py)
- [tests/unit/di_effect_tooling/test_work_tracking_policy.py](../../../../tests/unit/di_effect_tooling/test_work_tracking_policy.py)
- [scripts/run/run_work_tracking_cutover_dry_run.py](../../../../scripts/run/run_work_tracking_cutover_dry_run.py)
- [tests/unit/scripts/test_run_work_tracking_cutover_dry_run.py](../../../../tests/unit/scripts/test_run_work_tracking_cutover_dry_run.py)
- [scripts/run/run_work_tracking_master_switch_drill.py](../../../../scripts/run/run_work_tracking_master_switch_drill.py)
- [tests/unit/scripts/test_run_work_tracking_master_switch_drill.py](../../../../tests/unit/scripts/test_run_work_tracking_master_switch_drill.py)
- [scripts/run/run_work_tracking_master_switch_snapshot.py](../../../../scripts/run/run_work_tracking_master_switch_snapshot.py)
- [tests/unit/scripts/test_run_work_tracking_master_switch_snapshot.py](../../../../tests/unit/scripts/test_run_work_tracking_master_switch_snapshot.py)
- [scripts/run/run_work_tracking_ops_cycle.py](../../../../scripts/run/run_work_tracking_ops_cycle.py)
- [tests/unit/scripts/test_run_work_tracking_ops_cycle.py](../../../../tests/unit/scripts/test_run_work_tracking_ops_cycle.py)
- [scripts/ops/bootstrap_agentic_team_workspace.py](../../../../scripts/ops/bootstrap_agentic_team_workspace.py)
- docs/local-first-decoupling-blueprint/bp-008-execution-wave-status-and-next-batch.md
- docs/AGENTIC_TEAM_WORKSPACE.md

---

## Spec Delta

- None (profile composition and contract-alignment update).

---

## Risks

- Low: additive profile only; existing `agentic-team` behavior remains unchanged.

---

## Rollback

- Remove `agentic-team-gitlab` from MCP assembly and revert related tests/docs.

---

## Migration Notes

- Keep using `agentic-team` for YouTrack single-master paths.
- Use `agentic-team-gitlab` when running GitLab work-provider workflows.

---

## Evidence

- `var/evidence/w3_gitlab_profile_match/agentic-workflow-summary.json`
