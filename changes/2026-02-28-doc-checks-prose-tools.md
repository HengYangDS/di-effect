# Doc Checks Prose Tooling Integration

## Date

2026-02-28

---

## Summary

- Add codespell and vale to the doc check pipeline when available.
- Reduce duplicate markdown checks now covered by markdownlint rules.
- Update SSOT docs to reflect revised checks and tooling baseline.

---

## Impacted Modules

- `scripts/_shared/_doc_checks.py`
- `scripts/checks/check_markdown_line_breaks.py`
- `scripts/checks/check_markdown_format.py`
- `scripts/checks/check_markdown_structure.py`
- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`
- `docs/ssot/guides/reference/11_DOCUMENTATION_STYLE_GUIDE.md`

---

## Spec Delta

- Doc checks now run codespell + vale when installed; skipped otherwise.
- Markdownlint owns inline HTML and horizontal rule enforcement; custom checks focus on
  SSOT-specific rules.

---

## Risks

- Environments without vale/codespell will skip prose checks (doc checks still pass).
- Changes rely on markdownlint configuration staying enabled for overlap rules.

---

## Validation

- `python -m scripts.run.run_doc_checks_fast`

---

## Migration Notes

- Install vale and codespell to enable full prose checks in doc gates.
