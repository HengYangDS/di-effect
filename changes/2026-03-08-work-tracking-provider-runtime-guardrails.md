---
id: CHG-20260308-work-tracking-provider-runtime-guardrails
status: draft
owner: architecture-committee
date: 2026-03-08
summary: Add work-tracking provider policy/runtime helpers and checkpoint capture script for cross-dialog recovery.
links:
  decision: decisions/0006-enterprise-agentic-control-plane.md
  spec: specs/0007-enterprise-agentic-collaboration-platform.md
ssot_refs:
  - docs/ssot/planning/02/01_ENTERPRISE_AGENTIC_PLATFORM_CUTOVER_PLAYBOOK.md
  - docs/ssot/planning/02/02_CROSS_DIALOG_CONTINUITY_PROTOCOL.md
---

# Work Tracking Provider Runtime Guardrails


---

## Summary

Introduce runtime guardrails for work-tracking provider selection and add an explicit rollout checkpoint
capture script for cross-dialog execution recovery.


---

## Why

- Provider selection must stay policy-driven and runtime-validated.
- Unattended delivery needs durable checkpoint/handoff artifacts.
- GitLab-first cutover requires explicit, testable provider readiness checks.


---

## Scope

- Add work-tracking policy file under `.config/tooling/repo/`.
- Add provider policy/runtime modules in `di_effect_tooling`.
- Add `scripts/run/run_work_tracking_provider.py` for operator visibility.
- Add `scripts/ops/capture_rollout_checkpoint.py` and unit coverage.
- Update MCP assembly work_tracking mapping for `gitlab-first` without server conflict.


---

## Impacted Modules

- `.config/tooling/mcp/`
- `.config/tooling/repo/`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/`
- `packages/di-effect-tooling/src/di_effect_tooling/work_tracking/`
- `scripts/ops/`
- `scripts/run/`
- `tests/unit/di_effect_tooling/`
- `tests/unit/scripts/`


---

## Spec Delta

- Adds policy/runtime implementation details for the provider boundary defined by
  `specs/0007-enterprise-agentic-collaboration-platform.md`.
- Adds checkpoint capture execution contract to support cross-dialog continuity protocol.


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

- Work-tracking provider defaults to `gitlab`; YouTrack and DECP-2 remain selectable via policy.
- Checkpoint artifacts are written under `var/state/rollout/` for handoff recovery.


---

## Evidence

- Unit tests:
  - `tests/unit/di_effect_tooling/test_mcp_assembly.py`
  - `tests/unit/di_effect_tooling/test_work_tracking_policy.py`
  - `tests/unit/di_effect_tooling/test_work_tracking_provider.py`
  - `tests/unit/scripts/test_capture_rollout_checkpoint.py`
  - `tests/unit/scripts/test_run_work_tracking_provider.py`
- Governance checks:
  - `python -m scripts.checks.check_execution_boundary`
  - `python -m scripts.checks.check_section_governance --check`


---

## Rollback

- Revert this change set as one unit.
- Restore previous MCP assembly work_tracking provider selection if required.
