---
id: CHG-20260223-spec-tooling-decision
status: accepted
owner: unassigned
date: 2026-02-23
summary: Recorded the decision to use SpecKit as the primary repo-local spec workflow and keep SpecFact optional for enforcement.
links:
  spec:
  decision: decisions/active/0005-spec-tooling-speckit.md
ssot_refs: []
---

# Record Spec Tooling Decision

## Summary

- Recorded the decision to use SpecKit as the primary repo-local spec workflow and keep SpecFact
  optional for enforcement.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- `decisions/active/0005-spec-tooling-speckit.md`
- `decisions/README.md`

---

## Spec Delta

- None.

---

## Risks

- None.

---

## Validation

- Not run (doc-only).

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
