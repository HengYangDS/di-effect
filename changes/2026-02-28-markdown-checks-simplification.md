# Docs: simplify markdown checks

## Date

2026-02-28

---

## Summary

- Drop strict thematic break canonicalization and setext heading checks.
- Remove inline HTML break-tag detection from markdown line-break checks.
- Keep thematic break placement and table consistency checks intact.

---

## Impacted Modules

- scripts/checks/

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

## Migration Notes

- None.
