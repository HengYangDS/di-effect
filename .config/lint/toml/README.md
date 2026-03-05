# TOML Lint/Format Config

- `taplo.toml`: taplo format/lint settings (2-space indent, 120-col width, no key reorder).
  Readability profile:
  - keep multi-element arrays multiline (`array_auto_collapse = false`);
  - keep multiline array trailing commas (`array_trailing_comma = true`);
  - keep inline arrays compact (`compact_arrays = true`);
  - expand inline tables when needed and keep table formatting explicit
    (`inline_table_expand = true`, `compact_inline_tables = false`);
  - enforce one logical blank line between sections (`allowed_blank_lines = 1`).
- `format-style.toml`: Global config style SSOT consumed by config layout policy checks.
  It also pins Markdown/YAML readability baselines (line width, list styles, thematic breaks,
  yaml line-length policy) so formatter/linter pairs stay in sync.
  The `[principles]` section captures abstract goals (`tiered_line_width`, `stable_order`,
  `multiline_structures`, `deterministic_lists`, `low_noise_whitespace`) that are validated
  against concrete tool settings.
- `section-governance.toml`: Section header governance SSOT for all non-Markdown files.
  It defines scan scope, reusable profile families (`python`, `shell`, `config`, root-critical),
  and fixed formatting rules (divider/header spacing, trailing whitespace, divider consistency).
