---
id: CHG-20260222-spec-governance
status: accepted
owner: unassigned
date: 2026-02-22
summary: Introduce repository-local spec, change, and decision scaffolding with templates.
links:
  spec:
  decision:
ssot_refs: []
---

# Introduce Spec Governance Scaffolding

---

## Summary

Introduce repository-local spec, change, and decision scaffolding with templates.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [openspec/specs/](../../../specs)
- [openspec/changes/](../..)
- openspec/decisions/
- [scripts/checks](../../../../scripts/checks)
- [.pre-commit-config.yaml](../../../../.pre-commit-config.yaml)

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

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
