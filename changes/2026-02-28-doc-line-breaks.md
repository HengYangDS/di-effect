# Docs: fix header/footer line-break rendering

## Date

2026-02-28

---

## Summary

- Convert header guidance lines to list items so line breaks render correctly.
- Document the line-break rule in the style guide.
- Add reference-break normalizer and doc-check hook for header/footer guidance.

---

## Impacted Modules

- docs/ssot/
- scripts/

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

## Migration Notes

None.
