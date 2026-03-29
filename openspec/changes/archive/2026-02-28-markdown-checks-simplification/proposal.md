---
id: CHG-20260228-markdown-checks-simplification
status: accepted
owner: unassigned
date: 2026-02-28
summary: Drop strict thematic break canonicalization and setext heading checks.
links:
  spec:
  decision:
ssot_refs: []
---

# Docs: simplify markdown checks

---

## Summary

- Drop strict thematic break canonicalization and setext heading checks.
- Remove inline HTML break-tag detection from markdown line-break checks.
- Keep thematic break placement and table consistency checks intact.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/checks/](../../../../scripts/checks)

---

## Spec Delta

- Markdown lint rules relaxed for break and heading forms; core structure checks remain.

---

## Risks

- Some non-canonical break styles may slip into docs; rely on mdformat/markdownlint for style.

---

## Validation

- pre-commit (doc-checks-fast)

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
