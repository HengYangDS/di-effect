---
id: CHG-20260224-likec4-core-model
status: accepted
owner: unassigned
date: 2026-02-24
summary: Add a baseline LikeC4 model for the five-layer core architecture.
links:
  spec:
  decision: docs/dec/accepted/dec-003-architecture-tooling-likec4.md
ssot_refs: []
---

# LikeC4 Core Layers Model

---

## Summary

- Add a baseline LikeC4 model for the five-layer core architecture.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [tools/likec4/models/di_effect_core_layers.c4](../../../../tools/likec4/models/di_effect_core_layers.c4)

---

## Spec Delta

- Aligns with [docs/dec/accepted/dec-003-architecture-tooling-likec4.md](../../../../docs/dec/accepted/dec-003-architecture-tooling-likec4.md) and the SSOT five-layer model.

---

## Risks

- Minimal: documentation-only change; diagram tuning may be required.

---

## Validation

- Not run (model added only).

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
