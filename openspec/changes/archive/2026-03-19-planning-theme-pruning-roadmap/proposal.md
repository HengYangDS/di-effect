---
id: CHG-20260319-planning-theme-pruning-roadmap
status: accepted
owner: unassigned
date: 2026-03-19
summary: Add planning/02 theme-pruning roadmap under local-first decoupling blueprint.
links:
  spec:
  decision:
ssot_refs: []
---

# planning/02 theme-pruning roadmap

---

## Summary

- Add blueprint document:
  `docs/local-first-decoupling-blueprint/bp-014-p6-legacy-theme-pruning-roadmap.md`.

- Update blueprint index and execution wave status with roadmap reference.
- Define phased rules for retain/migrate/archive actions in `docs/ssot/planning/02`.

---

## Why

- Move P6 documentation cleanup from ad-hoc edits to an explicit batch roadmap.
- Keep migration traceability while steadily reducing legacy narrative ambiguity.

---

## Validation

- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- docs/local-first-decoupling-blueprint/bp-014-p6-legacy-theme-pruning-roadmap.md
- docs/local-first-decoupling-blueprint/README.md
- docs/local-first-decoupling-blueprint/bp-008-execution-wave-status-and-next-batch.md

---

## Spec Delta

- None (documentation governance roadmap only).

---

## Risks

- Low: roadmap introduces no runtime behavior changes.

---

## Rollback

- Revert this change set.

---

## Migration Notes

- This roadmap is an execution baseline for future batches; it does not archive files immediately.

---

## Evidence

- `docs/local-first-decoupling-blueprint/bp-014-p6-legacy-theme-pruning-roadmap.md`
