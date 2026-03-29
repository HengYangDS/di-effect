---
id: CHG-20260319-planning-archive-candidate-apply-wave2
status: accepted
owner: unassigned
date: 2026-03-19
summary: Apply second archive-candidate downshift wave for planning/02 master execution topic.
links:
  spec:
  decision:
ssot_refs: []
---

# planning archive-candidate apply wave-2

---

## Summary

- Move full historical content for `07-enterprise-agentic-master-execution-plan.md` into archive path:

  - `docs/ssot/planning/00/archive/07-enterprise-agentic-master-execution-plan.md`

- Replace original path under `docs/ssot/planning/02/` with compact pointer doc.
- Update planning queue/mapping and registry to reflect `Applied (Pointer)` state.

---

## Why

- Complete the `planning/02` archive-candidate queue for the four governance-heavy thematic docs.
- Keep migration-window rollback while reducing active historical payload.

---

## Validation

- `python -m scripts.run.run_planning_archive_candidate_queue_dry_run --no-run-gates`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- docs/ssot/planning/00/archive/07-enterprise-agentic-master-execution-plan.md
- docs/ssot/planning/02/07-enterprise-agentic-master-execution-plan.md
- docs/ssot/planning/02/README.md
- docs/ssot/REGISTRY.md
- docs/local-first-decoupling-blueprint/bp-008-execution-wave-status-and-next-batch.md
- docs/local-first-decoupling-blueprint/bp-014-p6-legacy-theme-pruning-roadmap.md
- docs/local-first-decoupling-blueprint/bp-015-p6-legacy-archive-candidate-queue.md

---

## Spec Delta

- None (documentation structure and governance wave).

---

## Risks

- Pointer files may remain longer than migration window if follow-up cleanup is delayed.

---

## Rollback

- `git revert <commit-sha>` for this wave.
- Or reverse move:

  - `git mv docs/ssot/planning/00/archive/07-enterprise-agentic-master-execution-plan.md docs/ssot/planning/02/`

---

## Migration Notes

- Pointer file remains intentionally during migration window and should be removed in a later wave.

---

## Evidence

- `docs/ssot/planning/00/archive/`
