---
id: CHG-20260319-planning-archive-authority-mapping-wave2
status: accepted
owner: unassigned
date: 2026-03-19
summary: Complete planning/02 wave-2 authority mapping and archive-candidate labeling.
links:
  spec:
  decision:
ssot_refs: []
---

# planning/02 wave-2 authority/archive labeling

## Summary

- Add `Current Authority` and `Archive Candidate` metadata to:
  - `docs/ssot/planning/02/04_ENTERPRISE_AGENTIC_FULL_PICTURE_BLUEPRINT.md`
  - `docs/ssot/planning/02/07_ENTERPRISE_AGENTIC_MASTER_EXECUTION_PLAN.md`
  - `docs/ssot/planning/02/10_AUTHORITY_LOCK_GITLAB_SINGLE_MASTER_PLAN.md`
  - `docs/ssot/planning/02/13_INFORMATION_ARCHITECTURE_CANONICALIZATION_PLAN.md`
- Add `Archive Candidate Exit Conditions` sections to the four files above.
- Add wave-2 mapping table to `docs/ssot/planning/02/README.md`.
- Update blueprint status and roadmap snapshot for this wave.

---

## Why

- Make historical planning docs explicitly non-authoritative while preserving migration traceability.
- Provide deterministic archive criteria instead of ad-hoc deletion.

---

## Validation

- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- docs/ssot/planning/02/04_ENTERPRISE_AGENTIC_FULL_PICTURE_BLUEPRINT.md
- docs/ssot/planning/02/07_ENTERPRISE_AGENTIC_MASTER_EXECUTION_PLAN.md
- docs/ssot/planning/02/10_AUTHORITY_LOCK_GITLAB_SINGLE_MASTER_PLAN.md
- docs/ssot/planning/02/13_INFORMATION_ARCHITECTURE_CANONICALIZATION_PLAN.md
- docs/ssot/planning/02/README.md
- docs/local-first-decoupling-blueprint/07_EXECUTION_WAVE_STATUS_AND_NEXT_BATCH.md
- docs/local-first-decoupling-blueprint/13_P6_PLANNING_02_THEME_PRUNING_ROADMAP.md

---

## Spec Delta

- None (documentation governance only).

---

## Risks

- Low: pointer updates could become stale if blueprint filenames change.

---

## Rollback

- Revert this change set; no runtime behavior impact.

---

## Migration Notes

- Keep archive-candidate files in migration window until runbook/evidence completeness checks pass.

---

## Evidence

- `docs/ssot/planning/02/README.md` (wave-2 mapping table)
