---
id: CHG-20260228-guidelines-split-and-policy-fixes
status: accepted
owner: unassigned
date: 2026-02-28
summary: Split guidelines into a lightweight entrypoint with modular docs under `rules/guidelines/`.
links:
  spec:
  decision:
ssot_refs: []
---

# Docs: modular guidelines and policy fixes

---

## Summary

- Split guidelines into a lightweight entrypoint with modular docs under `rules/guidelines/`.
- Update doc links/anchors after the split, including ADR section links.
- Harden Windows markdown target handling and refactor line-ending normalization.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- docs/ssot/
- [rules/](../../../../rules)
- [scripts/](../../../../scripts)

---

## Spec Delta

- Guidelines are now consumed via a progressive entrypoint with scoped, per-topic files.
- Policy/doc checks handle Windows long paths more defensively.

---

## Risks

Low. Changes are documentation and tooling hygiene.

---

## Validation

- python -m scripts.run.run_policy --mode fast

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
