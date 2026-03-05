# Automation Config

Automation learning configuration is centralized in:

- `.config/tooling/automation/learning.toml`
- `.config/tooling/automation/section-governance.toml`

Schema:

- `[learning].allowlist`: bare domain suffixes.
- `[learning].sources`: `http`/`https` URLs whose hosts must match `allowlist`.
- `[[profiles]]` with `name = "root-critical"` and `files = [...]`: root config files governed by
  `scripts.checks.check_section_headers`.

Legacy `.txt` split files are deprecated and must not be used.
