# Automation Config

Automation learning configuration is centralized in:

- [`.config/tooling/automation/learning.toml`](learning.toml)
- [`.config/tooling/repo/section_governance.toml`](../repo/section_governance.toml)
- optional `.config/tooling/repo/section_governance_exceptions.toml` when temporary waivers are
  active

Schema:

- `[learning].allowlist`: bare domain suffixes.
- `[learning].sources`: `http`/`https` URLs whose hosts must match `allowlist`.
- `[[profiles]]` with path and rule constraints: reusable section-header governance rules for
  non-Markdown files, enforced by
  `packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/cli` `sections.py`
  ([implementation][implementation-sections]).
- optional `[[exceptions]]` entries in `.config/tooling/repo/section_governance_exceptions.toml`:
  temporary, owned, expiring waivers for specific file/rule combinations. Missing default registry
  means zero active waivers.

Historical `.txt` split files are deprecated and must not be used.

[implementation-sections]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/cli/sections.py
