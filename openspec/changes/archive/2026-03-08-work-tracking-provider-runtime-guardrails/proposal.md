---
id: CHG-20260308-work-tracking-provider-runtime-guardrails
status: draft
owner: architecture-committee
date: 2026-03-08
summary: Add work-tracking provider guardrails, workflow/bootstrap integration, and checkpoint capture for cross-dialog recovery.
links:
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
spec: openspec/specs/README.md#agentic-oriented
ssot_refs:

  - docs/ssot/planning/02/01-enterprise-agentic-platform-cutover-playbook.md
  - docs/ssot/planning/02/02-cross-dialog-continuity-protocol.md
---

# Work Tracking Provider Runtime Guardrails

---

## Summary

Introduce runtime guardrails for work-tracking provider selection, integrate provider preflight into
bootstrap/workflow execution, and add explicit rollout checkpoint capture for cross-dialog recovery.

---

## Why

- Provider selection must stay policy-driven and runtime-validated.
- Unattended delivery needs durable checkpoint/handoff artifacts.
- GitLab provider-aligned cutover requires explicit, testable provider readiness checks.

---

## Scope

- Add work-tracking policy file under `.config/tooling/repo/`.
- Add provider policy/runtime modules in `di_effect_tooling`.
- Add `scripts/run/run_work_tracking_provider.py` for operator visibility.
- Add `scripts/ops/capture_rollout_checkpoint.py` and unit coverage.
- Update MCP assembly work_tracking mapping for GitLab-compatible profiles without server conflict.
- Refactor `bootstrap_agentic_team_workspace` into provider-aware startup/guidance flow.
- Add work-provider readiness preflight step to `run_agentic_workflow`.
- Sync runbook/quality inventory generated docs for new scripts and updated descriptions.

---

## Impacted Modules

- [.config/tooling/mcp/](../../../../.config/tooling/mcp)
- [.config/tooling/repo/](../../../../.config/tooling/repo)
- [packages/di-effect-tooling/src/di_effect_tooling/repo/](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo)
- [packages/di-effect-tooling/src/di_effect_tooling/work_tracking/](../../../../packages/di-effect-tooling/src/di_effect_tooling/work_tracking)
- [scripts/ops/](../../../../scripts/ops)
- [scripts/run/](../../../../scripts/run)
- [tests/unit/di_effect_tooling/](../../../../tests/unit/di_effect_tooling)
- [tests/unit/scripts/](../../../../tests/unit/scripts)

---

## Spec Delta

- Adds policy/runtime implementation details for the provider boundary defined by
  [OpenSpec agentic-oriented spec group](../../../specs/README.md#agentic-oriented).

- Adds checkpoint capture execution contract to support cross-dialog continuity protocol.
- Enforces MCP-profile/work-provider consistency during agentic workflow startup.

---

## Risks

- Policy/env requirements can block provider readiness until required variables are configured.
- Additional rollout artifacts can drift without continuous governance checks.

---

## Validation

- Run targeted unit tests for MCP assembly, work tracking helpers, and new scripts.
- Run execution boundary and section governance checks.
- Run compatibility matrix emulation for GitHub/GitLab flows in container.

---

## Migration Notes

- Work-tracking provider defaults to `gitlab`; YouTrack and legacy control-plane v2 remain
  selectable via policy.

- Checkpoint artifacts are written under `var/state/rollout/` for handoff recovery.

---

## Evidence

- Unit tests:

  - [tests/unit/di_effect_tooling/test_mcp_assembly.py](../../../../tests/unit/di_effect_tooling/test_mcp_assembly.py)
  - [tests/unit/di_effect_tooling/test_work_tracking_policy.py](../../../../tests/unit/di_effect_tooling/test_work_tracking_policy.py)
  - [tests/unit/di_effect_tooling/test_work_tracking_provider.py](../../../../tests/unit/di_effect_tooling/test_work_tracking_provider.py)
  - [tests/unit/scripts/test_bootstrap_agentic_team_workspace.py](../../../../tests/unit/scripts/test_bootstrap_agentic_team_workspace.py)
  - [tests/unit/scripts/test_run_agentic_workflow.py](../../../../tests/unit/scripts/test_run_agentic_workflow.py)
  - [tests/unit/scripts/test_capture_rollout_checkpoint.py](../../../../tests/unit/scripts/test_capture_rollout_checkpoint.py)
  - [tests/unit/scripts/test_run_work_tracking_provider.py](../../../../tests/unit/scripts/test_run_work_tracking_provider.py)

- Governance checks:

  - `python -m scripts.checks.check_execution_boundary`
  - `python -m scripts.checks.check_section_governance --check`
  - `python -m scripts.checks.check_policy_ssot_guard`
  - `python -m scripts.checks.check_mcp_render_contract`
  - `python -m scripts.checks.check_config_layout`

- Runtime smoke:

  - `python scripts/ops/bootstrap_agentic_team_workspace.py --mcp-profile agentic-team-gitlab --work-provider gitlab --skip-work-tracking --skip-install-mcp --skip-mcp-gates --skip-role-matrix --dry-run`
  - `python scripts/run/run_agentic_workflow.py --help`

---

## Rollback

- Revert this change set as one unit.
- Restore previous MCP assembly work_tracking provider selection if required.
