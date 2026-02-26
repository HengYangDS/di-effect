# Format Audit Docs and Template Schema Tests

## Date

2026-02-26

---

## Summary

- Documented format migration audit filters, cadence, and format advisor usage examples.
- Added a placeholder scan entry to the SSOT runbook.
- Added an FAQ to the format selection guide.
- Added unit coverage for format template schema reporting.

---

## Impacted Modules

- docs/ssot
- tests/unit/scripts

---

## Spec Delta

- Change note only; no new spec documents.

---

## Risks

- Low; documentation and unit tests only.

---

## Validation

- python -m scripts.maintenance.scan_placeholders --root docs/ssot

---

## Migration Notes

- None.
