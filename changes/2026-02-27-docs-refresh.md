# Docs: Refresh monitoring integration and references

## Date

2026-02-27

---

## Summary

- Update monitoring integration guidance to match current observability plugins.
- Fix outdated references in SSOT guides and example READMEs.
- Add doc formatting best-practice guidance for contributors.

---

## Impacted Modules

- docs/
- examples/

---

## Spec Delta

None (documentation-only update).

---

## Risks

Low. Documentation-only changes.

---

## Validation

- python -m scripts.checks.check_markdown_line_breaks
- python -m scripts.run.run_markdown_format --include-ssot

---

## Migration Notes

None.
