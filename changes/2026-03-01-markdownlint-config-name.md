# Markdownlint Config Naming Update

## Date

2026-03-01

---

## Summary

- Canonicalize markdownlint config to `.config/lint/markdown/.markdownlint-cli2.yaml`.
- Relax ordered list markers with `MD029: one_or_ordered`.
- Align lint layout policy and docs with the subdir layout and stable config name.
- Enforce the canonical markdownlint config path in `scripts.checks.check_markdown_lint`.

---

## Impacted Modules

- `.config/lint/markdown/.markdownlint-cli2.yaml`
- `.config/lint/README.md`
- `.config/lint/markdown/README.md`
- `docs/ssot/guides/reference/11_DOCUMENTATION_STYLE_GUIDE.md`
- `scripts/_shared/_lint_paths.py`
- `scripts/checks/check_config_layout.py`
- `scripts/checks/check_markdown_lint.py`

---

## Spec Delta

- Canonical markdownlint config is `.config/lint/markdown/.markdownlint-cli2.yaml`.
- Ordered list markers accept `1.` or ordered numbering via `MD029: one_or_ordered`.
- `scripts.checks.check_markdown_lint` rejects non-canonical `--lint-config` values.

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
  `.config/lint/markdown/.markdownlint-cli2.yaml`.
- Remove references to the deprecated flat config names (including
  `markdown.markdownlint-cli2.yaml`).
- The markdownlint config path is now stable; do not rename or relocate it.
