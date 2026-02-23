# Introduce Spec Governance Scaffolding

## Date

2026-02-22

---

## Summary

Introduce repository-local spec, change, and decision scaffolding with templates.

---

## Impacted Modules

- specs/
- changes/
- decisions/
- scripts/checks
- .pre-commit-config.yaml

---

## Spec Delta

- Add repo-first spec, change, and decision templates.
- Gate code changes on the presence of spec deltas.

---

## Risks

- Adds friction if spec deltas are forgotten.

---

## Validation

- Pre-commit check enforces spec delta requirement.

---

## Migration Notes

- None.
