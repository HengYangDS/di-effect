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

---

## Summary

- Add `Current Authority` and `Archive Candidate` metadata to:

  - `docs/ssot/planning/02/04-enterprise-agentic-full-picture-blueprint.md`
  - `docs/ssot/planning/02/07-enterprise-agentic-master-execution-plan.md`
  - `docs/ssot/planning/02/10-authority-lock-gitlab-single-master-plan.md`
  - `docs/ssot/planning/02/13-information-architecture-canonicalization-plan.md`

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

- docs/ssot/planning/02/04-enterprise-agentic-full-picture-blueprint.md
- docs/ssot/planning/02/07-enterprise-agentic-master-execution-plan.md
- docs/ssot/planning/02/10-authority-lock-gitlab-single-master-plan.md
- docs/ssot/planning/02/13-information-architecture-canonicalization-plan.md
- docs/ssot/planning/02/README.md
- docs/local-first-decoupling-blueprint/bp-008-execution-wave-status-and-next-batch.md
- docs/local-first-decoupling-blueprint/bp-014-p6-legacy-theme-pruning-roadmap.md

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
