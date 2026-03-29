---
id: CHG-20260227-placeholder-scan-and-cli-resources
status: accepted
owner: unassigned
date: 2026-02-27
summary: Moved ADR template under docs/ssot/adr/templates and updated references.
links:
  spec:
  decision:
ssot_refs: []
---

# Placeholder Scan and CLI Resource Tests

---

## Summary

- Moved ADR template under docs/ssot/adr/templates and updated references.
- Added placeholder scan guidance and cleaned ADR title examples.
- Added CLI resources command unit tests.
- Exposed format selection path classifiers as public helpers.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- docs/ssot
- [packages/di-effect-cli](../../../../packages/di-effect-cli)
- [tests/unit](../../../../tests/unit)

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

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
