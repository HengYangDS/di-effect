# Resources

This directory hosts non-code artifacts consumed by di-effect pipelines and examples.

## Structure

- `packs/`: versioned resource packs (scripts, data samples, schemas, templates).
- `registry/`: resource registry files that map `res://` URIs to content IDs and paths.
- `locks/`: release locks that pin resource hashes for reproducible runs.
- `schema/`: JSON schemas for pack/registry/lock data models.

---

## Resource URIs

Use logical URIs instead of absolute paths:

- `res://<org>/<pack>/<type>/<dialect?>/<scope>/<domain>/<name>@<version>`

Examples:

- `res://di-effect/examples/sql/common/examples/quant_scenarios/a_share_daily@v1`
- `res://di-effect/examples/ddb/examples/quant_scenarios/quant_factor_daily@v1`

Resolvers use the registry to locate content and verify hashes.

---

## Resolution

Resolution order:

1. `res://` / `resource://` URIs -> registry mapping
2. `cid:` / `sha256:` content ids -> registry lookup
3. `file://` URIs
4. Absolute paths
5. Relative paths under `DI_EFFECT_RESOURCE_ROOTS` / `DI_EFFECT_SCRIPTS_ROOTS`

Environment overrides:

- `DI_EFFECT_PACKS_ROOT`: root containing `packs/`
- `DI_EFFECT_RESOURCE_REGISTRY`: explicit registry path
- `DI_EFFECT_RESOURCE_LOCK`: optional lock file
- `DI_EFFECT_RESOURCE_ROOTS`: additional lookup roots
- `DI_EFFECT_RESOURCE_STRICT`: require registry for URIs
- `DI_EFFECT_RESOURCE_NO_VERIFY`: skip hash verification

Pack manifests are authored as `manifest.toml` for readability; schemas describe the same keys.

---

## Registry + Lock Generation

- Source of truth: pack manifests plus pack file layout under `resources/packs/`.
- Generate: `python -m scripts.generate.generate_resource_registry`
- Check: `python -m scripts.generate.generate_resource_registry --check`
- URI lint: `python -m scripts.checks.check_resource_uris`
- Convenience CLI: `python -m scripts.generate.resource_tool lock|check|add`

Test-only URIs should use `res://test/<pack>/...` or `res://local/<pack>/...` to avoid registry lint
failures.
