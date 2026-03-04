# Automation Config

Automation learning configuration is centralized in:

- `.config/tooling/automation/learning.toml`

Schema:

- `[learning].allowlist`: bare domain suffixes.
- `[learning].sources`: `http`/`https` URLs whose hosts must match `allowlist`.

Legacy `.txt` split files are deprecated and must not be used.
