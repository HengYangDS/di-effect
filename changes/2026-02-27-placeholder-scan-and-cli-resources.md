# Placeholder Scan and CLI Resource Tests

## Date

2026-02-27

---

## Summary

- Moved ADR template under docs/ssot/adr/templates and updated references.
- Added placeholder scan guidance and cleaned ADR title examples.
- Added CLI resources command unit tests.
- Exposed format selection path classifiers as public helpers.

---

## Impacted Modules

- docs/ssot
- packages/di-effect-cli
- tests/unit

---

## Spec Delta

- Change note only; no new spec documents.

---

## Risks

- None.

---

## Validation

- python -m scripts.maintenance.scan_placeholders
- python -m scripts.run.run_policy --evidence-tag 2026-02-26_resource_ultimate
- python -m scripts.run.run_tests --evidence-tag 2026-02-26_resource_ultimate

---

## Migration Notes

- None.
