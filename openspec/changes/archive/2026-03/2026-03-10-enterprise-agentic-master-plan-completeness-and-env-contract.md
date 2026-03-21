---
id: CHG-20260310-master-plan-completeness-and-env-contract
status: in_review
owner: architecture-committee
date: 2026-03-10
summary: Close planning completeness gaps, harden env layout contract, and align rollout orchestration evidence.
links:
  spec: openspec/specs/active/0007-enterprise-agentic-collaboration-platform.md
  decision: openspec/decisions/active/0007-provider-boundary-and-single-master-enforcement.md
ssot_refs:
  - docs/ssot/planning/02/07_ENTERPRISE_AGENTIC_MASTER_EXECUTION_PLAN.md
  - docs/ssot/planning/02/12_CUTOVER_STAGE_ORCHESTRATION_PROTOCOL.md
  - docs/ssot/planning/02/15_OPERATIONAL_CLOSEOUT_PILOT_CHECKLIST_AND_DRY_RUN.md
---

# Enterprise Agentic Master Plan Completeness And Env Contract

## Summary

Strengthen the enterprise agentic master plan into a single authoritative execution entry, align
cutover documentation with rollout implementation, and add deterministic `.env.tools.local`
structure governance.

---

## Why

The planning surface had partial coverage of full-dialog constraints and inconsistent linkage between
documentation and executable orchestration details. The env layout contract also required explicit
automation to avoid hidden drift between template and local runtime overlays.

---

## Impacted Modules

- `docs/ssot/planning/02/07_ENTERPRISE_AGENTIC_MASTER_EXECUTION_PLAN.md`
- `docs/ssot/planning/02/06_UNATTENDED_EXECUTION_FULL_ROADMAP.md`
- `docs/ssot/planning/02/12_CUTOVER_STAGE_ORCHESTRATION_PROTOCOL.md`
- `docs/ssot/planning/02/15_OPERATIONAL_CLOSEOUT_PILOT_CHECKLIST_AND_DRY_RUN.md`
- `docs/ssot/planning/02/README.md`
- `scripts/maintenance/sync_tools_env_local.py`
- `scripts/maintenance/run_cutover_stage_rollout.py`
- `scripts/maintenance/run_autonomy_full_rollout.py`
- `packages/di-effect-tooling/src/di_effect_tooling/cli/inventory.py`

---

## Spec Delta

- Clarify and enforce enterprise-first, GitLab-first, Docker-first, and IDE-neutral invariants in
  the master execution plan.
- Add explicit constraint coverage matrix and minimal middle-layer architecture boundary.
- Add semantic execution wave naming rule (no opaque phase labels in operator-facing planning).
- Add mandatory env layout contract check (`sync_tools_env_local --check`) to rollout baseline.
- Ensure CLI inventory sentence parsing does not truncate dot-prefixed tokens (for example
  `.env.tools.local`).

---

## Risks

- Over-constraining tool boundaries may reduce short-term local flexibility.
- Documentation and script coupling can drift if future script changes skip planning updates.

Mitigation:

- Keep script checks as source of enforcement and treat planning docs as explicit contract mirrors.
- Keep runbook inventory auto-sync and doc checks in the mandatory closeout lane.

---

## Validation

- `python -m ruff check packages/di-effect-tooling/src/di_effect_tooling/cli/inventory.py tests/unit/di_effect_tooling/test_cli_inventory.py`
- `pytest -q --no-cov tests/unit/di_effect_tooling/test_cli_inventory.py tests/unit/scripts/test_sync_tools_env_local.py tests/unit/scripts/test_run_cutover_stage_rollout.py tests/unit/scripts/test_run_autonomy_full_rollout.py`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.maintenance.sync_tools_env_local --check`
- `python -m scripts.checks.check_agentic_toolchain_runtime`
- `python -m scripts.maintenance.run_cutover_stage_rollout --fast --keep-going --no-capture-checkpoints --env-file .config/env/tools/.env.tools.local`

---

## Rollback

- Revert this change note and associated planning/script deltas in one batch commit.
- Restore previous rollout protocol wording if stage baseline contract change causes policy mismatch.

---

## Migration Notes

- No compatibility layer is introduced.
- Existing explicit exceptions remain unchanged: `di-effect-compat` and py36+ compatibility.

---

## Evidence

- `var/artifacts/autonomy/cutover_stage_rollout_report.json`
- `var/artifacts/openspec/spec_toolchain_probe.live.json`
- `var/state/rollout/checkpoints/`
- `var/state/rollout/handoffs/`
