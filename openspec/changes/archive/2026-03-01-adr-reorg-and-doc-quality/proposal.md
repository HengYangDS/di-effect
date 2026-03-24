---
id: CHG-20260301-adr-reorg-and-doc-quality
status: accepted
owner: unassigned
date: 2026-03-01
summary: Restructure ADRs into per-ADR directories and archive the superseded ADR-019.
links:
  spec:
  decision:
ssot_refs: []
---

# ADR reorg and doc quality pass (2026-03-01)

---

## Summary

- Restructure ADRs into per-ADR directories and archive the superseded ADR-019.
- Align ADR index/readme/reference map links to the new layout.
- Update doc linting to allow section fragments to start at H3 while keeping global rules intact.
- Add Windows long-path safe IO in the Markdown formatter and a line-ending normalization helper.
- Refresh doc auto blocks, metadata, and prose wording to clear lint/freshness checks.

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
