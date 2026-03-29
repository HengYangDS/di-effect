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

---

## Summary

- Skip migration observation window and remove pointer files:

  - `docs/ssot/planning/02/04-enterprise-agentic-full-picture-blueprint.md`
  - `docs/ssot/planning/02/07-enterprise-agentic-master-execution-plan.md`
  - `docs/ssot/planning/02/10-authority-lock-gitlab-single-master-plan.md`
  - `docs/ssot/planning/02/13-information-architecture-canonicalization-plan.md`

- Rewrite active links to archive paths or blueprint authority.
- Update queue roadmap/docs registry and dry-run script to the finalized state.

---

## Why

- User-approved strategy changed from migration-window observation to immediate cleanup.
- Keeping pointer files after archive apply would preserve unnecessary legacy surface in `planning/02`.

---

## Impacted Modules

- docs/ssot/planning/02/README.md
- docs/ssot/planning/02/01-enterprise-agentic-platform-cutover-playbook.md
- docs/ssot/planning/02/06-unattended-execution-full-roadmap.md
- docs/ssot/planning/02/14-openspec-inventory-and-cutover-matrix.md
- docs/ssot/planning/README.md
- docs/ssot/planning/00/archive/13-information-architecture-canonicalization-plan.md
- docs/ssot/REGISTRY.md
- docs/local-first-decoupling-blueprint/bp-008-execution-wave-status-and-next-batch.md
- docs/local-first-decoupling-blueprint/bp-014-p6-legacy-theme-pruning-roadmap.md
- docs/local-first-decoupling-blueprint/bp-015-p6-legacy-archive-candidate-queue.md
- [scripts/run/run_planning_archive_candidate_queue_dry_run.py](../../../../scripts/run/run_planning_archive_candidate_queue_dry_run.py)
- [scripts/maintenance/run_cutover_stage_rollout.py](../../../../scripts/maintenance/run_cutover_stage_rollout.py)
- [OpenSpec agentic-oriented spec group](../../../specs/README.md#agentic-oriented)
- [docs/dec/accepted/dec-007-provider-boundary-and-single-master-enforcement.md](../../../../docs/dec/accepted/dec-007-provider-boundary-and-single-master-enforcement.md)
- docs/ssot/planning/02/04-enterprise-agentic-full-picture-blueprint.md (deleted)
- docs/ssot/planning/02/07-enterprise-agentic-master-execution-plan.md (deleted)
- docs/ssot/planning/02/10-authority-lock-gitlab-single-master-plan.md (deleted)
- docs/ssot/planning/02/13-information-architecture-canonicalization-plan.md (deleted)

---

## Spec Delta

- None (documentation and governance surface cleanup).

---

## Risks

- Historical inbound links to removed pointer files can break if consumers relied on old `planning/02` paths.

---

## Migration Notes

- Migration-window pointer retention is explicitly ended in this wave.
- Archive copies under `docs/ssot/planning/00/archive/` are now the only retained historical versions.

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
