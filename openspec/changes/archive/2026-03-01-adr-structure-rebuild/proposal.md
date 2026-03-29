---
id: CHG-20260301-adr-structure-rebuild
status: accepted
owner: unassigned
date: 2026-03-01
summary: Reorganize ADRs into per-ADR directories, archive the superseded ADR-019, and refresh ADR navigation references.
links:
  spec:
  decision:
ssot_refs: []
---

# ADR structure rebuild and doc tooling follow-up (2026-03-01)

---

## Summary

- Reorganize ADRs into per-ADR directories, archive the superseded ADR-019, and refresh ADR
  navigation references.

- Adjust doc linting and formatting tooling for section fragments and Windows long-path handling.
- Refresh doc metadata, auto blocks, and prose lint wording to pass governance checks.
- Add a line-ending normalization helper and document size exemptions for registry scale.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- None.

---

## Spec Delta

- None.

---

## Risks

- Low; documentation note normalization only.

---

## Validation

- Not run (documentation normalization only).

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
