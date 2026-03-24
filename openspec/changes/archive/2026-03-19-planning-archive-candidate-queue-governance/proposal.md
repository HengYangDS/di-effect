---
id: CHG-20260319-planning-archive-candidate-queue-governance
status: accepted
owner: unassigned
date: 2026-03-19
summary: Add executable archive-candidate queue for planning/02 theme-pruning.
links:
  spec:
  decision:
ssot_refs: []
---

# planning/02 archive-candidate queue

---

## Summary

- Add `docs/local-first-decoupling-blueprint/bp-015-p6-legacy-archive-candidate-queue.md`.
- Define candidate scope (`04/10/13`) and deferred anchor (`07`) with queue states.
- Define batch execution template: `precheck -> dry-run -> apply -> validate -> release`.
- Update blueprint index and execution status docs with queue reference.

---

## Why

- Convert archive-candidate labeling into a repeatable operational process.
- Prevent ad-hoc archive moves that break references or lose rollbackability.

---

## Validation

- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- docs/local-first-decoupling-blueprint/bp-015-p6-legacy-archive-candidate-queue.md
- docs/local-first-decoupling-blueprint/README.md
- docs/local-first-decoupling-blueprint/bp-008-execution-wave-status-and-next-batch.md
- docs/local-first-decoupling-blueprint/bp-014-p6-legacy-theme-pruning-roadmap.md

---

## Spec Delta

- None (documentation governance process only).

---

## Risks

- Low: queue commands use recommended target path that still requires batch-time confirmation.

---

## Rollback

- Revert this documentation-only change set.

---

## Migration Notes

- Keep queue files in migration window; do not move source docs until precheck and dry-run are green.

---

## Evidence

- `docs/local-first-decoupling-blueprint/bp-015-p6-legacy-archive-candidate-queue.md`
