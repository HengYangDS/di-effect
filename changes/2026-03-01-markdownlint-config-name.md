# Markdownlint Config Naming Update

## Date

2026-03-01

---

## Summary

- Move markdownlint config to a domain-prefixed YAML name ending in `.markdownlint-cli2.yaml`.
- Keep ordered lists strict with `MD029: one`.
- Align lint layout policy and docs with the new config name.

---

## Impacted Modules

- `.config/lint/markdown.markdownlint-cli2.yaml`
- `.config/lint/README.md`
- `.config/lint/markdown.md`
- `docs/ssot/guides/reference/11_DOCUMENTATION_STYLE_GUIDE.md`
- `scripts/_shared/_lint_paths.py`
- `scripts/checks/check_config_layout.py`
- `scripts/checks/check_markdown_lint.py`

---

## Spec Delta

- Markdownlint config file must be named `*.markdownlint-cli2.yaml` (no leading dot) to satisfy
  markdownlint-cli2 while avoiding dotfiles.
- Ordered list markers are normalized to `1.` via `MD029` style `one`.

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

- Update any overrides or editor settings to point at
  `.config/lint/markdown.markdownlint-cli2.yaml`.
