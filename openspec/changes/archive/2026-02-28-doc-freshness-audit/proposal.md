---
id: CHG-20260228-doc-freshness-audit
status: accepted
owner: unassigned
date: 2026-02-28
summary: Add a doc freshness audit auto block and report.
links:
  spec:
  decision:
ssot_refs: []
---

# Docs: add freshness audit auto block

---

## Summary

- Add a doc freshness audit auto block and report.
- Extend auto-block updater to render governance freshness status.
- Register the audit in SSOT core index and registry.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [.config/tooling/](../../../../.config/tooling)
- docs/ssot/
- [scripts/maintenance/](../../../../scripts/maintenance)

---

## Spec Delta

- Doc governance now emits a freshness audit report under SSOT core.

---

## Risks

Low. Audit output is derived from existing metadata and can be regenerated.

---

## Validation

- python -m scripts.maintenance.update_doc_auto_blocks
- python -m scripts.checks.check_doc_freshness --all

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
