---
id: CHG-20260228-docs-audit-round2
status: accepted
owner: unassigned
date: 2026-02-28
summary: Refresh documentation counts and ADR index references.
links:
  spec:
  decision:
ssot_refs: []
---

# Docs: audit counts, install guidance, and notebook setup

---

## Summary

- Refresh documentation counts and ADR index references.
- Fix install/update guidance and script registry endpoint naming.
- Update notebook setup instructions.
- Normalize tables in selected DolphinDB research docs.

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

- python -m scripts.run.run_markdown_format --include-ssot
- python -m scripts.checks.check_markdown_line_breaks

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
