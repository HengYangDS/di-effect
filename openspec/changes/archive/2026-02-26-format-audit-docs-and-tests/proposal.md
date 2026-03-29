---
id: CHG-20260226-format-audit-docs-and-tests
status: accepted
owner: unassigned
date: 2026-02-26
summary: Documented format migration audit filters, cadence, and format advisor usage examples.
links:
  spec:
  decision:
ssot_refs: []
---

# Format Audit Docs and Template Schema Tests

---

## Summary

- Documented format migration audit filters, cadence, and format advisor usage examples.
- Added a placeholder scan entry to the SSOT runbook.
- Added an FAQ to the format selection guide.
- Added unit coverage for format template schema reporting.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- docs/ssot
- [tests/unit/scripts](../../../../tests/unit/scripts)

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

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
