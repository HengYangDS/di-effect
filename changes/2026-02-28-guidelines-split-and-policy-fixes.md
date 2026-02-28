# Docs: modular guidelines and policy fixes

## Date

2026-02-28

---

## Summary

- Split guidelines into a lightweight entrypoint with modular docs under `rules/guidelines/`.
- Update doc links/anchors after the split, including ADR section links.
- Harden Windows markdown target handling and refactor line-ending normalization.

---

## Impacted Modules

- docs/ssot/
- rules/
- scripts/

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

## Migration Notes

None.
