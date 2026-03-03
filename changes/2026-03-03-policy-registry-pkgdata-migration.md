# 2026-03-03 Policy Registry `pkgdata` Migration

- Scope: `di-effect-data` policy registry payload paths
- Type: Breaking refactor + path SSOT alignment

## Summary

- Migrated policy registry payload files from code-adjacent path:
  - `di_effect_data/policy/registry.toml`
  - `di_effect_data/policy/registry.json`
- To package-data path:
  - `di_effect_data/pkgdata/policy/registry.toml`
  - `di_effect_data/pkgdata/policy/registry.json`
- Updated policy registry loader to read packaged TOML from
  `files('di_effect_data').joinpath('pkgdata', 'policy', 'registry.toml')`.
- Updated JSON export script output path to the new `pkgdata` location.
- Updated format-selection allowlist metadata and synchronized guide tables.
- Rewrote SSOT docs and planning/ADR references to the new registry path.

---

## Validation

- Existing registry loader behavior preserved for explicit custom path overrides.
- Generated JSON export remains deterministic and unchanged in content.
