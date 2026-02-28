# Docs: remove MyST toctree and refresh notebook issue link

## Date

2026-02-28

---

## Summary

- Remove MyST toctree directive from [docs/rules/guidelines.md](../docs/rules/guidelines.md) and
  replace with plain Markdown links.
- Refresh the notebooks README issue link to point at the internal GitLab tracker.
- Normalize wrapping in DolphinDB research docs via mdformat.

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
- python var/tmp/doc_audit.py
- python var/tmp/ref_audit.py

---

## Migration Notes

None.
