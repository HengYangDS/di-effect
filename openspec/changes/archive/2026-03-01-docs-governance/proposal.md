---
id: CHG-20260301-docs-governance
status: accepted
owner: unassigned
date: 2026-03-01
summary: Enforce lychee as a mandatory external link check in doc checks.
links:
  spec:
  decision:
ssot_refs: []
---

# Docs governance updates (2026-03-01)

---

## Summary

- Enforce lychee as a mandatory external link check in doc checks.
- Allow loose metadata lists in SSOT metadata validation (mdformat-compatible).
- Add Windows long-path handling for text IO to prevent doc check failures.
- Refresh doc runbook entries and status list to remove stale counts.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- None.

---

## Spec Delta

- None.

---

## Risks

- Low; documentation note normalization only.

---

## Validation

- Not run (documentation normalization only).

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
