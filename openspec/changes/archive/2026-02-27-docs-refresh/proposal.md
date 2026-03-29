---
id: CHG-20260227-docs-refresh
status: accepted
owner: unassigned
date: 2026-02-27
summary: Update monitoring integration guidance to match current observability plugins.
links:
  spec:
  decision:
ssot_refs: []
---

# Docs: Refresh monitoring integration and references

---

## Summary

- Update monitoring integration guidance to match current observability plugins.
- Fix outdated references in SSOT guides and example READMEs.
- Add doc formatting best-practice guidance for contributors.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [docs/](../../../../docs)
- [examples/](../../../../examples)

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

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
