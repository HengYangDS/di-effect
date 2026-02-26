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

Legacy pack-relative resolution (pre-`res://`) is not supported.

Environment overrides:

- `DI_EFFECT_PACKS_ROOT`: root containing `packs/`
- `DI_EFFECT_PACKS_ROOTS`: additional pack roots (path-separated)
- `DI_EFFECT_PACK_SOURCES_FILE`: TOML file listing extra pack roots (defaults to
  `resources/pack-sources.toml` if present)
- `DI_EFFECT_RESOURCE_REGISTRY`: explicit registry path
- `DI_EFFECT_RESOURCE_LOCK`: optional lock file
- `DI_EFFECT_RESOURCE_ROOTS`: additional lookup roots
- `DI_EFFECT_SCRIPTS_ROOTS`: legacy alias for resource roots
- `DI_EFFECT_RESOURCE_STRICT`: require registry for URIs (default true; set to `0` to allow
  fallback)
- `DI_EFFECT_RESOURCE_NO_VERIFY`: skip hash verification
- `DI_EFFECT_RESOURCE_AUDIT_PATH`: append JSONL audit records for each resolution

Default pack sources live at `resources/pack-sources.toml`.

Pack sources file format (TOML, paths may be absolute or relative to the file):

```toml
schema_version = 1
roots = ["/abs/path/resources/packs"]

[[sources]]
root = "/abs/other/packs"
name = "partner-repo"
mode = "readonly"
trust = "allowlist"
```

Optional fields for each source include `name`, `mode`, `trust`, `readonly`, and `notes`.

Optional per-pack metadata overrides live alongside the pack manifest:

`resources/packs/<pack>/metadata.toml`:

```toml
schema_version = 1

[resources."res://di-effect/examples/sql/common/examples/quant_scenarios/a_share_daily@v1"]
owner = "analytics"
add_tags = ["gold"]
deprecated = true
```

JSON overrides are supported via `metadata.json` with the same structure.

Pack manifests are authored as `manifest.toml` for readability; schemas describe the same keys.

---

## Registry + Lock Generation

- Source of truth: pack manifests plus pack file layout under `resources/packs/`.
- Generate: `python -m scripts.generate.generate_resource_registry`
- Check: `python -m scripts.generate.generate_resource_registry --check`
- URI lint: `python -m scripts.checks.check_resource_uris`
- Script location check: `python -m scripts.checks.check_resource_script_locations`
- Health: `python -m scripts.generate.resource_tool health`
- Pack init: `python -m scripts.generate.resource_tool init-pack --name <pack>`
- Metadata overrides: `python -m scripts.generate.resource_tool metadata --uri <res://...>`
- Pack sources: `python -m scripts.generate.resource_tool sources-list|sources-add`
- Convenience CLI: `python -m scripts.generate.resource_tool lock|check|add`

Test-only URIs should use `res://test/<pack>/...` or `res://local/<pack>/...` to avoid registry lint
failures.
