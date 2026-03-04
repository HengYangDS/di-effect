# Fast Doc Checks + Config Layout Updates

## Date

2026-02-22

---

## Summary

- Move mdformat config into `.config/lint/markdown/mdformat.toml`.
- Add fast doc checks for changed Markdown files.
- Extend doc link checks with changed-only diff support.
- Add `just doc-checks-fast` and document it in the runbook.

---

## Impacted Modules

- `scripts/lint/check_doc_links.py`
- `scripts/run/run_doc_checks_fast.py`
- `scripts/_shared/_mdformat_utils.py`
- `.config/lint/markdown/mdformat.toml`
- `justfile`
- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`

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

## Migration Notes

- Use `just doc-checks-fast` for quick doc linting on changed Markdown.
