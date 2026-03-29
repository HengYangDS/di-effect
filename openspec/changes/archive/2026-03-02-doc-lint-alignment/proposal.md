---
id: CHG-20260302-doc-lint-alignment
status: accepted
owner: unassigned
date: 2026-03-02
summary: Normalize Markdown line wrapping to satisfy markdownlint MD013 across SSOT, examples, and config docs.
links:
  spec:
  decision:
ssot_refs: []
---

# Doc Lint Alignment and Core Title Prefixes

---

## Summary

- Normalize Markdown line wrapping to satisfy markdownlint MD013 across SSOT, examples, and config docs.
- Prefix SSOT core-series H1 titles with their series number (00-06).
- Replace underscore-based placeholder emphasis with plain SET_ME to satisfy MD050.
- Move ADR-001/ADR-029 appendix-heavy sections back to appendix files to reduce main ADR length.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- `docs/ssot/core/**`
- `docs/ssot/guides/**`
- `docs/ssot/adr/**`
- [examples/README.md](../../../../examples/README.md)
- [examples/CONTRIBUTING.md](../../../../examples/CONTRIBUTING.md)
- [.config/env/README.md](../../../../.config/env/README.md)

---

## Spec Delta

- SSOT core documents now require H1 titles starting with the series number (for example, 00 or 01).
- Markdown content is wrapped to a 100-character line length to comply with MD013.
- ADR appendices host large illustrative content, with main ADRs referencing the appendix files.

---

## Risks

- Large doc diffs may increase merge conflict risk for in-flight documentation changes.

---

## Validation

- `python -m scripts.run.run_markdown_format`
- `python -m scripts.run.run_doc_checks`
- `python -m scripts.checks.check_config_layout`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
