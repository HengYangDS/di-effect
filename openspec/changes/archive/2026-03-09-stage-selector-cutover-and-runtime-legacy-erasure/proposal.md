---
id: CHG-20260309-stage-selector-cutover-and-runtime-legacy-erasure
status: draft
owner: architecture-committee
date: 2026-03-09
summary: Replace phase-based runtime selectors with stage-based contracts and erase rollout selector legacy across scripts, Docker runtime wiring, and docs.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-007-provider-boundary-and-single-master-enforcement.md
ssot_refs:

  - docs/ssot/planning/02/12-cutover-stage-orchestration-protocol.md
  - docs/ssot/planning/02/06-unattended-execution-full-roadmap.md
  - docs/ssot/guides/reference/autonomous-execution.md
---

# Stage Selector Cutover and Runtime Legacy Erasure

---

## Summary

Cut over autonomy orchestration from phase-style selectors to stage-style selectors and remove
legacy execution flag residue from runtime entrypoints and Docker scheduler wiring.

---

## Why

- Phase selectors in active execution surfaces conflicted with the semantic stage model.
- Unattended rollout requires one selector contract with no dual-path compatibility residue.
- Docker runtime health checks and scheduler loops must execute the same canonical command surface.

---

## Impacted Modules

- [scripts/maintenance/run_single_agent_orchestrator.py](../../../../scripts/maintenance/run_single_agent_orchestrator.py)
- [scripts/maintenance/run_autonomy_full_rollout.py](../../../../scripts/maintenance/run_autonomy_full_rollout.py)
- [scripts/maintenance/run_autonomy_foundation_rollout.py](../../../../scripts/maintenance/run_autonomy_foundation_rollout.py)
- [scripts/maintenance/run_temporal_governance_cycle.py](../../../../scripts/maintenance/run_temporal_governance_cycle.py)
- [scripts/maintenance/manage_temporal_schedules.py](../../../../scripts/maintenance/manage_temporal_schedules.py)
- [scripts/maintenance/manage_autonomy_service.py](../../../../scripts/maintenance/manage_autonomy_service.py)
- [scripts/maintenance/manage_autonomy_runtime.py](../../../../scripts/maintenance/manage_autonomy_runtime.py)
- [scripts/maintenance/run_cutover_stage_rollout.py](../../../../scripts/maintenance/run_cutover_stage_rollout.py)
- [scripts/checks/check_legacy_selector_residue.py](../../../../scripts/checks/check_legacy_selector_residue.py)
- `scripts/maintenance/plan_ty_debt_waves.py`
- [scripts/run/run_markdown_format.py](../../../../scripts/run/run_markdown_format.py)
- [tools/autonomy/docker-compose.autonomy-dev.yml](../../../../tools/autonomy/docker-compose.autonomy-dev.yml)
- [tools/autonomy/scripts/run_scheduler.sh](../../../../tools/autonomy/scripts/run_scheduler.sh)
- [.config/env/tools/.env.tools.example](../../../../.config/env/tools/.env.tools.example)
- [.config/env/tools/README.md](../../../../.config/env/tools/README.md)
- `docs/ssot/guides/reference/autonomous-execution.md`
- `docs/ssot/guides/reference/autonomy-foundation-rollout.md`
- [justfile](../../../../justfile)
- [tests/unit/scripts/](../../../../tests/unit/scripts)
- [tests/unit/scripts/test_check_spec_deltas.py](../../../../tests/unit/scripts/test_check_spec_deltas.py)
- [tests/unit/scripts/test_check_legacy_selector_residue.py](../../../../tests/unit/scripts/test_check_legacy_selector_residue.py)
- [tests/unit/scripts/test_run_cutover_stage_rollout.py](../../../../tests/unit/scripts/test_run_cutover_stage_rollout.py)

---

## Spec Delta

- Runtime selector contract now uses `stage` and `cycle_stage`.
- Legacy `--phase` and `--cycle-phase` execution flags are removed from active script surfaces.
- Docker scheduler env wiring now uses `AUTONOMY_CYCLE_STAGE`.
- Legacy-erasure rollout stage now includes a dedicated selector residue gate.

---

## Risks

- Existing local aliases/scripts that still pass removed selector flags will fail.
- Runtime environments using `AUTONOMY_CYCLE_PHASE` must migrate to `AUTONOMY_CYCLE_STAGE`.

---

## Validation

- `pytest --no-cov -q tests/unit/scripts/test_run_single_agent_orchestrator.py`
  `tests/unit/scripts/test_run_autonomy_full_rollout.py`
  `tests/unit/scripts/test_run_autonomy_foundation_rollout.py`
  `tests/unit/scripts/test_run_temporal_governance_cycle.py`
  `tests/unit/scripts/test_manage_temporal_schedules.py`
  `tests/unit/scripts/test_manage_autonomy_service.py`
  `tests/unit/scripts/test_manage_autonomy_runtime.py`

- `python -m scripts.checks.check_doc_registry`
- `python -m scripts.docs.generate_ssot_views --check`
- `python -m scripts.checks.check_no_shims_or_deprecated --full-scope --exclude-tests`
- `python -m scripts.checks.check_legacy_selector_residue`
- `python -m scripts.checks.check_py36_compat`
- `python -m scripts.maintenance.run_cutover_stage_rollout --fast --keep-going --env-file .config/env/tools/.env.tools.local`

---

## Rollback

- Revert this change set as one unit.
- Restore phase selector flags and old env keys only if emergency recovery is required.

---

## Migration Notes

- Migrate automation to `--stage` and `--cycle-stage`.
- Migrate env overlay key to `AUTONOMY_CYCLE_STAGE`.
- `di-effect-compat` package and Python 3.6+ compatibility mechanisms remain unchanged.

---

## Evidence

- Unit tests and gate outputs captured from the validation command set above.
- Cutover stage rollout report: `var/artifacts/autonomy/cutover_stage_rollout_report.json`
