---
id: CHG-20260222-doc-checks-fast
status: accepted
owner: unassigned
date: 2026-02-22
summary: Move mdformat config into `.config/lint/markdown/mdformat.toml`.
links:
  spec:
  decision:
ssot_refs: []
---

# Fast Doc Checks + Config Layout Updates

---

## Summary

- Move mdformat config into `.config/lint/markdown/mdformat.toml`.
- Add fast doc checks for changed Markdown files.
- Extend doc link checks with changed-only diff support.
- Add `just doc-checks-fast` and document it in the runbook.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/lint/check_doc_links.py](../../../../scripts/lint/check_doc_links.py)
- [scripts/run/run_doc_checks_fast.py](../../../../scripts/run/run_doc_checks_fast.py)
- `scripts/_shared/_mdformat_utils.py`
- [.config/lint/markdown/mdformat.toml](../../../../.config/lint/markdown/mdformat.toml)
- [justfile](../../../../justfile)
- `docs/ssot/guides/reference/runbook-registry.md`

---

## Spec Delta

- Add RUN-74A for fast doc checks in the runbook.

---

## Risks

- Low: mdformat config path moved under `.config/lint/markdown/`; fallback logic keeps config
  discovery if missing.

---

## Validation

- `python -m pre_commit run --all-files`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Use `just doc-checks-fast` for quick doc linting on changed Markdown.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
