# Docs: governance policy, auto blocks, and freshness gate

## Date

2026-02-28

---

## Summary

- Add governance config (.config/tooling/docs/governance.toml) and freshness checks.
- Add auto-block updater for status metrics and wire into doc checks.
- Update 00_STATUS and high-impact doc metadata.
- Prefer mdformat/markdownlint CLI when available in doc checks.

---

## Impacted Modules

- .config/
- docs/
- scripts/

---

## Spec Delta

- Documentation governance policy added under `.config/tooling/docs/`.

---

## Risks

Low. Doc checks now enforce freshness on high-impact docs and auto blocks.

---

## Validation

- python -m scripts.maintenance.update_doc_auto_blocks
- python -m scripts.checks.check_doc_freshness
- python -m scripts.run.run_markdown_format --include-ssot
- python -m scripts.run.run_doc_checks_fast

---

## Migration Notes

None.
