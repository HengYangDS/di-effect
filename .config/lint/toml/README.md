# TOML Lint/Format Config

- [`taplo.toml`](taplo.toml): taplo format/lint settings (2-space indent, 100-col width, no key
  reorder). Readability profile:

  - keep multi-element arrays multiline (`array_auto_collapse = false`);
  - keep multiline array trailing commas (`array_trailing_comma = true`);
  - keep inline arrays compact (`compact_arrays = true`);
  - expand inline tables when needed and keep table formatting explicit
    (`inline_table_expand = true`, `compact_inline_tables = false`);
  - enforce one logical blank line between sections (`allowed_blank_lines = 1`).

- [`format-style.toml`](format-style.toml): Global config style SSOT consumed by config policy
  checks. It also pins Python/Markdown/YAML readability baselines (line width, list styles, thematic
  breaks, yaml line-length policy) so formatter/linter pairs stay in sync. The `[principles]`
  section captures abstract goals (`tiered_line_width`, `stable_order`, `multiline_structures`,
  `deterministic_lists`, `low_noise_whitespace`) that are validated against concrete tool settings.
- Section header governance is not part of TOML formatter/linter policy. It lives at
  [`.config/tooling/repo/section_governance.toml`][policy-section-governance]. Optional custom
  waivers, when needed, use `.config/tooling/repo/section_governance_exceptions.toml`; missing
  default registry means zero waivers.

[policy-section-governance]: ../../tooling/repo/section_governance.toml
