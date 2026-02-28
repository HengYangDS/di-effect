# Docs: add freshness audit auto block

## Date

2026-02-28

---

## Summary

- Add a doc freshness audit auto block and report.
- Extend auto-block updater to render governance freshness status.
- Register the audit in SSOT core index and registry.

---

## Impacted Modules

- .config/tooling/
- docs/ssot/
- scripts/maintenance/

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

## Migration Notes

None.
