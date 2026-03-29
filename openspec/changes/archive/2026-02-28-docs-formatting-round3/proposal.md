---
id: CHG-20260228-docs-formatting-round3
status: accepted
owner: unassigned
date: 2026-02-28
summary: Remove MyST toctree directive from [rules/guidelines.md](../../../../rules/guidelines.md) and replace with plain Markdown links.
links:
  spec:
  decision:
ssot_refs: []
---

# Docs: remove MyST toctree and refresh notebook issue link

---

## Summary

- Remove MyST toctree directive from [rules/guidelines.md](../../../../rules/guidelines.md) and
  replace with plain Markdown links.

- Refresh the notebooks README issue link to point at the internal GitLab tracker.
- Normalize wrapping in DolphinDB research docs via mdformat.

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
- python var/tmp/doc_audit.py
- python var/tmp/ref_audit.py

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
