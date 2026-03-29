---
id: CHG-20260227-policy-list-disabled-steps
status: accepted
owner: unassigned
date: 2026-02-27
summary: Keep policy steps in list output when doc checks are disabled.
links:
  spec:
  decision:
ssot_refs: []
---

# Policy List Keeps Disabled Steps

---

## Summary

- Keep policy steps in list output when doc checks are disabled.
- Mark disabled steps explicitly so list-json output remains stable.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)

---

## Spec Delta

- None.

---

## Risks

- None.

---

## Validation

- Not run (pre-commit hook failed before commit).

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
