---
id: CHG-20260228-doc-checks-prose-tools
status: accepted
owner: unassigned
date: 2026-02-28
summary: Add codespell and vale when available; require lychee for external link checks.
links:
  spec:
  decision:
ssot_refs: []
---

# Doc Checks Prose Tooling Integration

---

## Summary

- Add codespell and vale when available; require lychee for external link checks.
- Reduce duplicate markdown checks now covered by markdownlint rules.
- Update SSOT docs to reflect revised checks and tooling baseline.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- `scripts/_shared/_doc_checks.py`
- [scripts/checks/check_markdown_line_breaks.py](../../../../scripts/checks/check_markdown_line_breaks.py)
- [scripts/checks/check_markdown_format.py](../../../../scripts/checks/check_markdown_format.py)
- [scripts/checks/check_markdown_structure.py](../../../../scripts/checks/check_markdown_structure.py)
- `docs/ssot/guides/reference/runbook-registry.md`
- `docs/ssot/guides/reference/documentation-style-guide.md`
- [.config/tooling/docs/lychee.toml](../../../../.config/tooling/docs/lychee.toml)

---

## Spec Delta

- Doc checks now run codespell + vale when installed; lychee is required.
- Markdownlint owns inline HTML and horizontal rule enforcement; custom checks focus on
  SSOT-specific rules.

---

## Risks

- Environments without vale/codespell will skip prose checks (doc checks still pass).
- Missing lychee fails full doc checks.
- External link checks can be slower or flaky depending on network conditions.
- Changes rely on markdownlint configuration staying enabled for overlap rules.

---

## Validation

- `python -m scripts.run.run_doc_checks_fast`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Install vale and codespell for prose checks; lychee is required for full doc checks.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
