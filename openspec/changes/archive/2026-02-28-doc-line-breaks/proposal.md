---
id: CHG-20260228-doc-line-breaks
status: accepted
owner: unassigned
date: 2026-02-28
summary: Convert header guidance lines to list items so line breaks render correctly.
links:
  spec:
  decision:
ssot_refs: []
---

# Docs: fix header/footer line-break rendering

---

## Summary

- Convert header guidance lines to list items so line breaks render correctly.
- Document the line-break rule in the style guide.
- Add reference-break normalizer and doc-check hook for header/footer guidance.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- docs/ssot/
- [scripts/](../../../../scripts)

---

## Spec Delta

- Documentation style now requires explicit list/paragraph breaks for visible line breaks.
- Doc checks include reference-break normalization for header/footer guidance.

---

## Risks

Low. Changes are formatting-only and improve rendering consistency.

---

## Validation

- python -m scripts.run.run_markdown_format --include-ssot
- python -m scripts.maintenance.normalize_markdown_reference_breaks

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
