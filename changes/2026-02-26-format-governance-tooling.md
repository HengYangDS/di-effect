# Add Format Governance Tooling

## Date

2026-02-26

---

## Summary

Add shared format selection policy helpers, template schema validation, migration audit, and a
doctor format advisor.

---

## Impacted Modules

- packages/di-effect-cli
- scripts/checks
- scripts/maintenance
- scripts/run
- resources/schema
- resources/locks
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

## Migration Notes

- None.
