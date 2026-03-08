# Doc Lint Alignment and Core Title Prefixes

## Date

2026-03-02

---

## Summary

- Normalize Markdown line wrapping to satisfy markdownlint MD013 across SSOT, examples, and config docs.
- Prefix SSOT core-series H1 titles with their series number (00-06).
- Replace underscore-based placeholder emphasis with plain SET_ME to satisfy MD050.
- Move ADR-001/ADR-029 appendix-heavy sections back to appendix files to reduce main ADR length.

---

## Impacted Modules

- `docs/ssot/core/**`
- `docs/ssot/guides/**`
- `docs/ssot/adr/**`
- `examples/README.md`
- `examples/CONTRIBUTING.md`
- `.config/env/README.md`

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

## Migration Notes

- None.
