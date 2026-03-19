---
id: CHG-20260319-planning-archive-candidate-apply-wave1
status: accepted
owner: unassigned
date: 2026-03-19
summary: Apply first archive-candidate downshift wave for planning/02 thematic docs.
links:
  spec:
  decision:
ssot_refs: []
---

# planning archive-candidate apply wave-1

## Summary

- Move full historical content for three thematic planning docs into archive path:
  - `docs/ssot/planning/00/02_ARCHIVE/04_ENTERPRISE_AGENTIC_FULL_PICTURE_BLUEPRINT.md`
  - `docs/ssot/planning/00/02_ARCHIVE/10_AUTHORITY_LOCK_GITLAB_SINGLE_MASTER_PLAN.md`
  - `docs/ssot/planning/00/02_ARCHIVE/13_INFORMATION_ARCHITECTURE_CANONICALIZATION_PLAN.md`
- Replace original paths under `docs/ssot/planning/02/` with compact pointer docs.
- Keep migration-window rollback by preserving original filenames as pointers.
- Update planning index and blueprint execution/queue docs to reflect `Applied (Pointer)` state.

---

## Why

- Reduce active thematic payload in `planning/02` while preserving historical traceability.
- Prevent large-scale link breakage during migration window.

---

## Validation

- `pytest -q --no-cov tests/unit/scripts/test_run_policy.py tests/unit/scripts/test_run_planning_archive_candidate_queue_dry_run.py`
- `python -m scripts.run.run_planning_archive_candidate_queue_dry_run --no-run-gates`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- docs/ssot/planning/00/02_ARCHIVE/04_ENTERPRISE_AGENTIC_FULL_PICTURE_BLUEPRINT.md
- docs/ssot/planning/00/02_ARCHIVE/10_AUTHORITY_LOCK_GITLAB_SINGLE_MASTER_PLAN.md
- docs/ssot/planning/00/02_ARCHIVE/13_INFORMATION_ARCHITECTURE_CANONICALIZATION_PLAN.md
- docs/ssot/planning/02/04_ENTERPRISE_AGENTIC_FULL_PICTURE_BLUEPRINT.md
- docs/ssot/planning/02/10_AUTHORITY_LOCK_GITLAB_SINGLE_MASTER_PLAN.md
- docs/ssot/planning/02/13_INFORMATION_ARCHITECTURE_CANONICALIZATION_PLAN.md
- docs/ssot/planning/02/README.md
- docs/local-first-decoupling-blueprint/07_EXECUTION_WAVE_STATUS_AND_NEXT_BATCH.md
- docs/local-first-decoupling-blueprint/13_P6_PLANNING_02_THEME_PRUNING_ROADMAP.md
- docs/local-first-decoupling-blueprint/14_P6_PLANNING_02_ARCHIVE_CANDIDATE_QUEUE.md

---

## Spec Delta

- None (documentation structure and governance wave).

---

## Risks

- Pointer files may linger too long if follow-up cleanup is not scheduled.

---

## Rollback

- `git revert <commit-sha>` for this wave.
- Or reverse move:
  - `git mv docs/ssot/planning/00/02_ARCHIVE/04_ENTERPRISE_AGENTIC_FULL_PICTURE_BLUEPRINT.md docs/ssot/planning/02/`
  - `git mv docs/ssot/planning/00/02_ARCHIVE/10_AUTHORITY_LOCK_GITLAB_SINGLE_MASTER_PLAN.md docs/ssot/planning/02/`
  - `git mv docs/ssot/planning/00/02_ARCHIVE/13_INFORMATION_ARCHITECTURE_CANONICALIZATION_PLAN.md docs/ssot/planning/02/`

---

## Migration Notes

- Pointer files remain intentionally during migration window and should be removed in a later wave.

---

## Evidence

- `docs/ssot/planning/00/02_ARCHIVE/`
