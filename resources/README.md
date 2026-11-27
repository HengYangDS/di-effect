# Resources

This directory hosts non-code artifacts consumed by di-effect pipelines and examples.

---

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

- `res://di-effect/examples/sql/common/examples/quant-scenarios/a-share-daily@v1`
- `res://di-effect/examples/ddb/examples/quant-scenarios/quant-factor-daily@v1`

Resolvers use the registry to locate content and verify hashes.

---

## Resolution

Resolution order:

1. `res://` URIs -> registry mapping
1. `sha256:` content ids -> registry lookup
1. `file://` URIs
1. Absolute paths
1. Relative paths under `DI_EFFECT_RESOURCE_ROOTS`

Pack-relative resolution (pre-`res://`) is not supported.

Environment overrides:

- `DI_EFFECT_PACKS_ROOT`: root containing `packs/`
- `DI_EFFECT_PACKS_ROOTS`: additional pack roots (path-separated)
- `DI_EFFECT_PACK_SOURCES_FILE`: TOML file listing extra pack roots (defaults to
  [`resources/pack-sources.toml`](pack-sources.toml) if present)
- `DI_EFFECT_RESOURCE_REGISTRY`: explicit registry path
- `DI_EFFECT_RESOURCE_LOCK`: optional lock file
- `DI_EFFECT_RESOURCE_ROOTS`: additional lookup roots
- `DI_EFFECT_RESOURCE_STRICT`: require registry for URIs (default true; set to `0` to allow
  fallback)
- `DI_EFFECT_RESOURCE_NO_VERIFY`: skip hash verification
- `DI_EFFECT_RESOURCE_AUDIT_PATH`: append JSONL audit records for each resolution

Default pack sources live at [`resources/pack-sources.toml`](pack-sources.toml).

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

[resources."res://di-effect/examples/sql/common/examples/quant-scenarios/a-share-daily@v1"]
owner = "analytics"
add_tags = ["gold"]
deprecated = true
```

JSON overrides are supported via `metadata.json` with the same structure.

Pack manifests are authored as `manifest.toml` for readability; schemas describe the same keys.

`di-effect resources init-pack` writes each manifest twice, as `manifest.toml` and as
`manifest.json` with the same content. The resource commands read `manifest.toml` and fall back to
`manifest.json` only when the TOML file is absent; `di-effect resources schema` fails when the two
differ.

---

## Registry + Lock Generation

- Source of truth: pack manifests plus pack file layout under `resources/packs/`.
- Canonical pack layout: `resources/packs/<pack>/<type>/...` such as `sql/common/...` or
  `ddb/examples/...`.
- Generate: `di-effect resources lock`
- Check: `di-effect resources check`
- Resolve: `di-effect resources resolve <res://...>`
- Schema: `di-effect resources schema`
- URI lint: `di-effect resources uris`
- Location check: `di-effect resources locations`
- Plugin manifest schema: `di-effect resources plugin-manifest-schema`
- Pack authoring and metadata editing happen directly under `resources/packs/`.

Test-only URIs should use `res://test/<pack>/...` or `res://local/<pack>/...` to avoid registry lint
failures.
