---
id: CHG-20260226-format-governance-tooling
status: accepted
owner: unassigned
date: 2026-02-26
summary: Add shared format selection policy helpers, template schema validation, migration audit, and a.
links:
  spec:
  decision:
ssot_refs: []
---

# Add Format Governance Tooling

---

## Summary

Add shared format selection policy helpers, template schema validation, migration audit, and a
doctor format advisor.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-cli](../../../../packages/di-effect-cli)
- [scripts/checks](../../../../scripts/checks)
- [scripts/maintenance](../../../../scripts/maintenance)
- [scripts/run](../../../../scripts/run)
- [resources/schema](../../../../resources/schema)
- [resources/locks](../../../../resources/locks)
- docs/ssot/guides/reference

---

## Spec Delta

- Introduce a tracked format compliance baseline and template schema validation.
- Add migration audit and format advisor tooling to operationalize format decisions.

---

## Risks

- Additional policy checks require keeping reports current.

---

## Validation

- python -m scripts.checks.check_format_template_schema
- python -m scripts.maintenance.format_migration_audit
- python -m scripts.run.run_policy --mode full

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
