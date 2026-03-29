---
id: CHG-20260310-work-tracking-provider-contract-completeness-gate
status: draft
owner: architecture-committee
date: 2026-03-10
summary: Add a dedicated provider/adapter contract completeness gate and wire it into provider_readiness rollout.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - docs/ssot/planning/02/09-provider-readiness-boundary-productionization-plan.md
  - docs/ssot/planning/02/11-provider-authority-acceptance-gate-catalog.md
  - docs/ssot/planning/02/06-unattended-execution-full-roadmap.md
  - docs/ssot/planning/02/07-enterprise-agentic-master-execution-plan.md
---

# Work-Tracking Provider Contract Completeness Gate

---

## Summary

Added a dedicated control-plane contract gate that validates provider semantics as a single cohesive
policy:

- GitLab remains single-master lifecycle authority.
- YouTrack remains adapter-only.
- legacy task orchestrator stays orchestration-only and is prohibited as lifecycle truth.
- MCP contract profiles stay compatible with work-tracking provider constraints.
- `.env.tools.example` covers all provider-required environment keys.

---

## Why

- Existing gates validated lock semantics and workflow summary shape, but contract completeness was
  distributed and not explicit as one provider-readiness sentinel.

- Provider and adapter coupling needs a single deterministic gate for unattended progression.
- Missing provider env key examples create avoidable onboarding and recovery failures.

---

## Impacted Modules

- [scripts/checks/check_work_tracking_provider_contract.py](../../../../scripts/checks/check_work_tracking_provider_contract.py)
- [scripts/maintenance/run_cutover_stage_rollout.py](../../../../scripts/maintenance/run_cutover_stage_rollout.py)
- [scripts/ops/bootstrap_agentic_team_workspace.py](../../../../scripts/ops/bootstrap_agentic_team_workspace.py)
- [tests/unit/scripts/test_check_work_tracking_provider_contract.py](../../../../tests/unit/scripts/test_check_work_tracking_provider_contract.py)
- [tests/unit/scripts/test_bootstrap_agentic_team_workspace.py](../../../../tests/unit/scripts/test_bootstrap_agentic_team_workspace.py)
- [tests/unit/scripts/test_run_cutover_stage_rollout.py](../../../../tests/unit/scripts/test_run_cutover_stage_rollout.py)
- [.config/env/tools/.env.tools.example](../../../../.config/env/tools/.env.tools.example)
- `docs/ssot/planning/02/09-provider-readiness-boundary-productionization-plan.md`
- `docs/ssot/planning/02/11-provider-authority-acceptance-gate-catalog.md`
- `docs/ssot/planning/02/06-unattended-execution-full-roadmap.md`

---

## Spec Delta

- Added dedicated provider/adapter contract sentinel:
  `python -m scripts.checks.check_work_tracking_provider_contract`.

- Added provider contract completeness step under `provider_readiness` in the cutover rollout lane.
- Added `doc auto-block sync lane` under `operational_closeout` so final docs-fast gate runs on
  up-to-date auto blocks.

- Added provider guard + provider/adapter contract preflight gates to
  `bootstrap_agentic_team_workspace` before runtime startup and MCP install steps.

- Added unit coverage for provider contract semantics and rollout stage command composition.
- Added missing YouTrack provider required keys to `.env.tools.example` so readiness contracts are
  self-documented and reproducible.

---

## Risks

- Contract checks can fail when MCP profile or policy semantics change without synchronized updates.
- Additional strictness in provider semantics may block unattended runs until policy drift is fixed.

---

## Rollback

- Revert this change as one unit if provider contract hardening must be paused.
- Remove the provider contract step from `provider_readiness` rollout ordering.

---

## Migration Notes

- No runtime migration is required for existing GitLab-first workflows.
- Teams using YouTrack adapter mode must keep `DI_EFFECT_YOUTRACK_URL`, `DI_EFFECT_YOUTRACK_TOKEN`,
  and `DI_EFFECT_YOUTRACK_PROJECT` configured.

---

## Validation

- `python -m scripts.checks.check_work_tracking_provider_contract`
- `pytest --no-cov tests/unit/scripts/test_check_work_tracking_provider_contract.py tests/unit/scripts/test_run_cutover_stage_rollout.py`
- `python -m scripts.maintenance.run_cutover_stage_rollout --keep-going --env-file .config/env/tools/.env.tools.local`

---

## Evidence

- [var/artifacts/autonomy/cutover_stage_rollout_report.json](../../../../var/artifacts/autonomy/cutover_stage_rollout_report.json)
