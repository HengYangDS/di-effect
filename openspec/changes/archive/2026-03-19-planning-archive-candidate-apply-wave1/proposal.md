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

---

## Summary

- Move full historical content for three thematic planning docs into archive path:

  - `docs/ssot/planning/00/archive/04-enterprise-agentic-full-picture-blueprint.md`
  - `docs/ssot/planning/00/archive/10-authority-lock-gitlab-single-master-plan.md`
  - `docs/ssot/planning/00/archive/13-information-architecture-canonicalization-plan.md`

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

- docs/ssot/planning/00/archive/04-enterprise-agentic-full-picture-blueprint.md
- docs/ssot/planning/00/archive/10-authority-lock-gitlab-single-master-plan.md
- docs/ssot/planning/00/archive/13-information-architecture-canonicalization-plan.md
- docs/ssot/planning/02/04-enterprise-agentic-full-picture-blueprint.md
- docs/ssot/planning/02/10-authority-lock-gitlab-single-master-plan.md
- docs/ssot/planning/02/13-information-architecture-canonicalization-plan.md
- docs/ssot/planning/02/README.md
- docs/local-first-decoupling-blueprint/bp-008-execution-wave-status-and-next-batch.md
- docs/local-first-decoupling-blueprint/bp-014-p6-legacy-theme-pruning-roadmap.md
- docs/local-first-decoupling-blueprint/bp-015-p6-legacy-archive-candidate-queue.md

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

  - `git mv docs/ssot/planning/00/archive/04-enterprise-agentic-full-picture-blueprint.md docs/ssot/planning/02/`
  - `git mv docs/ssot/planning/00/archive/10-authority-lock-gitlab-single-master-plan.md docs/ssot/planning/02/`
  - `git mv docs/ssot/planning/00/archive/13-information-architecture-canonicalization-plan.md docs/ssot/planning/02/`

---

## Migration Notes

- Pointer files remain intentionally during migration window and should be removed in a later wave.

---

## Evidence

- `docs/ssot/planning/00/archive/`
