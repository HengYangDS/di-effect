# Docs: audit counts, install guidance, and notebook setup

## Date

2026-02-28

---

## Summary

- Refresh documentation counts and ADR index references.
- Fix install/update guidance and script registry endpoint naming.
- Update notebook setup instructions.
- Normalize tables in selected DolphinDB research docs.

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

- python -m scripts.run.run_markdown_format --include-ssot
- python -m scripts.checks.check_markdown_line_breaks

---

## Migration Notes

None.
