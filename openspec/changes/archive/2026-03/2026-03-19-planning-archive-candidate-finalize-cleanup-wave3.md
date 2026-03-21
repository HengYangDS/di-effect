---
id: CHG-20260319-planning-archive-candidate-finalize-cleanup-wave3
status: accepted
owner: unassigned
date: 2026-03-19
summary: Finalize planning/02 archive-candidate cleanup by removing migration-window pointer files.
links:
  spec:
  decision:
ssot_refs: []
---

# planning archive-candidate finalize cleanup wave-3

## Summary

- Skip migration observation window and remove pointer files:
  - `docs/ssot/planning/02/04_ENTERPRISE_AGENTIC_FULL_PICTURE_BLUEPRINT.md`
  - `docs/ssot/planning/02/07_ENTERPRISE_AGENTIC_MASTER_EXECUTION_PLAN.md`
  - `docs/ssot/planning/02/10_AUTHORITY_LOCK_GITLAB_SINGLE_MASTER_PLAN.md`
  - `docs/ssot/planning/02/13_INFORMATION_ARCHITECTURE_CANONICALIZATION_PLAN.md`
- Rewrite active links to archive paths or blueprint authority.
- Update queue roadmap/docs registry and dry-run script to the finalized state.

---

## Why

- User-approved strategy changed from migration-window observation to immediate cleanup.
- Keeping pointer files after archive apply would preserve unnecessary legacy surface in `planning/02`.

---

## Impacted Modules

- docs/ssot/planning/02/README.md
- docs/ssot/planning/02/01_ENTERPRISE_AGENTIC_PLATFORM_CUTOVER_PLAYBOOK.md
- docs/ssot/planning/02/06_UNATTENDED_EXECUTION_FULL_ROADMAP.md
- docs/ssot/planning/02/14_OPENSPEC_INVENTORY_AND_CUTOVER_MATRIX.md
- docs/ssot/planning/README.md
- docs/ssot/planning/00/02_ARCHIVE/13_INFORMATION_ARCHITECTURE_CANONICALIZATION_PLAN.md
- docs/ssot/REGISTRY.md
- docs/local-first-decoupling-blueprint/07_EXECUTION_WAVE_STATUS_AND_NEXT_BATCH.md
- docs/local-first-decoupling-blueprint/13_P6_LEGACY_THEME_PRUNING_ROADMAP.md
- docs/local-first-decoupling-blueprint/14_P6_LEGACY_ARCHIVE_CANDIDATE_QUEUE.md
- scripts/run/run_planning_archive_candidate_queue_dry_run.py
- scripts/maintenance/run_cutover_stage_rollout.py
- openspec/specs/active/0008-provider-boundary-and-control-plane-lock.md
- openspec/decisions/active/0007-provider-boundary-and-single-master-enforcement.md
- docs/ssot/planning/02/04_ENTERPRISE_AGENTIC_FULL_PICTURE_BLUEPRINT.md (deleted)
- docs/ssot/planning/02/07_ENTERPRISE_AGENTIC_MASTER_EXECUTION_PLAN.md (deleted)
- docs/ssot/planning/02/10_AUTHORITY_LOCK_GITLAB_SINGLE_MASTER_PLAN.md (deleted)
- docs/ssot/planning/02/13_INFORMATION_ARCHITECTURE_CANONICALIZATION_PLAN.md (deleted)

---

## Spec Delta

- None (documentation and governance surface cleanup).

---

## Risks

- Historical inbound links to removed pointer files can break if consumers relied on old `planning/02` paths.

---

## Migration Notes

- Migration-window pointer retention is explicitly ended in this wave.
- Archive copies under `docs/ssot/planning/00/02_ARCHIVE/` are now the only retained historical versions.

---

## Evidence

- `var/artifacts/docs/planning_archive_candidate_queue_dry_run.live.json`

---

## Validation

- `python -m scripts.run.run_planning_archive_candidate_queue_dry_run --no-run-gates`
- `pytest -q --no-cov tests/unit/scripts/test_run_planning_archive_candidate_queue_dry_run.py tests/unit/scripts/test_sync_specfact_drift_gitlab.py`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Rollback

- `git revert <commit-sha>` for this wave to restore pointer files and link mapping.
