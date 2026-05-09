# Markdown Lint

Configs for Markdown formatting and linting.

---

## Files

- [`.markdownlint-cli2.yaml`](.markdownlint-cli2.yaml): markdownlint-cli2 config. Canonical filename
  and location; do not rename or relocate.
- [`mermaid.json`](mermaid.json): Mermaid CLI config used by render checks. This is the repo-level
  Mermaid visual baseline (spacing, typography, palette, and `flowchart.defaultRenderer=elk`) and
  should remain the default for most diagrams.
- [`mdformat.toml`](mdformat.toml): mdformat config used by `di-effect docs format markdown` and
  documentation quality checks.
- [`mdformat-strict.toml`](mdformat-strict.toml): strict-audit mdformat profile. Keep its `wrap`
  value aligned with [`mdformat.toml`](mdformat.toml) and markdownlint `MD013.line_length`.

---

## List Style

- Ordered lists use repeated `1.` markers (`MD029.style = one`).
- `mdformat` keeps `number = false` so formatting preserves the repeated-marker policy instead of
  renumbering sibling items.
