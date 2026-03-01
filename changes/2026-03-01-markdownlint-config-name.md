# Markdownlint Config Naming Update

## Date

2026-03-01

---

## Summary

- Rename markdownlint config to `.markdownlint-cli2.yaml` (canonical dotfile name).
- Relax ordered list markers with `MD029: one_or_ordered`.
- Align lint layout policy and docs with the dotfile config name.

---

## Impacted Modules

- `.config/lint/.markdownlint-cli2.yaml`
- `.config/lint/README.md`
- `.config/lint/markdown.md`
- `docs/ssot/guides/reference/11_DOCUMENTATION_STYLE_GUIDE.md`
- `scripts/_shared/_lint_paths.py`
- `scripts/checks/check_config_layout.py`
- `scripts/checks/check_markdown_lint.py`

---

## Spec Delta

- Canonical markdownlint config is `.markdownlint-cli2.yaml`.
- Ordered list markers accept `1.` or ordered numbering via `MD029: one_or_ordered`.

---

## Risks

- Any local tooling referencing the old JSONC config name will need to update.
- Custom scripts that expect JSONC may need to read YAML instead.

---

## Validation

- `python -m scripts.checks.check_config_layout`
- `python -m scripts.checks.check_markdown_lint`

---

## Migration Notes

- Update any overrides or editor settings to point at `.config/lint/.markdownlint-cli2.yaml`.
- Remove references to the deprecated `markdown.markdownlint-cli2.yaml` name.
