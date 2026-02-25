# Format Selection Guide

- **Status**: Active
- **Last Updated**: 2026-02-25
- **Reference map**: [data platform SSOT](../data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa ->
  Shu -> Yong)

Back: [README.md](README.md)

---

## Goals

- Provide deterministic format selection for repo-authored configs and artifacts.
- Keep core parsing surface minimal and predictable.
- Preserve interoperability for external tools and schemas.

---

## Scope

- Applies to files versioned in this repo (excluding runtime artifacts under `var/`).
- Does not replace ADR-021 (config adapter boundary) or ADR-026 (serialization strategy).
- External tool formats remain tool-driven (docker-compose, dbt, Dagster).

---

## Selection Rules (Primary)

| Use Case                              | Format | Rationale                          |
| ------------------------------------- | ------ | ---------------------------------- |
| Human-authored config or manifest     | TOML   | Comments + stable diffs            |
| Machine output, schemas, locks, tests | JSON   | Deterministic + tool-friendly      |
| Tool-mandated config                  | YAML   | Ecosystem standard (tool-specific) |

---

## Decision Filters

- Human vs machine authored (TOML for human, JSON for machine output).
- Required schema strictness (XSD/Proto/Avro implies non-text tooling).
- Ecosystem constraints (tool mandates override preferences).
- Diff stability and reviewability (avoid high-noise formats).
- Parser/compat cost (do not expand core parsers without SSOT/ADR approval).

---

## Repo Examples

- TOML: `pyproject.toml`, `resources/packs/examples/manifest.toml`,
  `packages/di-effect-data/src/di_effect_data/policy/registry.toml`
- JSON: `resources/schema/*.json`, `resources/locks/release.lock.json`, `tests/snapshots/**`
- YAML: `tools/**/docker-compose.*.yml`, `tools/dbt/dbt_project.yml`, `tools/dagster/dagster.yaml`

---

## Config Adapter Boundary

- Core config adapter supports TOML/JSON/.env (ADR-021).
- YAML parsing is out of core scope; if required, parse externally and map into typed configs.

---

## Dual-Format Pattern (Allowed)

- When human-friendly TOML is the source of truth and JSON is required by tooling, keep TOML
  canonical and export JSON.
- Example: `packages/di-effect-data/src/di_effect_data/policy/registry.toml` is authoritative; JSON
  export via `scripts/generate/export_policy_registry_json.py` writes
  `packages/di-effect-data/src/di_effect_data/policy/registry.json`.

---

## Do Not

- Do not migrate JSON schemas/locks/snapshots to TOML/YAML.
- Do not introduce YAML as a core config format.
- Do not store generated JSON under non-`var/` paths unless explicitly part of the repo contract.

---

## Other Formats (Conditional)

These are not default choices. Use only when ecosystem or contract constraints require them.

### XML

- Use only for external schema/tool contracts (XSD, SOAP, legacy integrations).
- Avoid for repo-authored configs due to verbosity and diff noise.

### INI/CFG

- Suitable for minimal flat settings.
- Not expressive enough for nested config; avoid for core configs.

### HCL

- Consider only for HashiCorp tooling alignment.
- Requires extra parser; treat as tool-bound.

### JSON5/JSONC

- Use only when tooling mandates; not a standard interchange format.
- Keep canonical data in TOML/JSON when possible.

### Config Languages (Jsonnet/CUE/Dhall/Nickel/Starlark)

- Use for generating TOML/JSON, not as repo source of truth.
- Treat generated outputs as artifacts (follow `var/` policy).

### Binary/Wire (Protobuf/Avro/CBOR/MsgPack/FlatBuffers)

- Use for wire protocols or high-throughput storage.
- Not suitable for human-authored repo config.

---

## References

- [ADR-021: Configuration Adapter and Syntax Sugar Specification](../../adr/ADR-021-CONFIG_DSL_SYNTAX_SUGAR.md)
- [ADR-026: Serde Serialization Strategy](../../adr/ADR-026-SERIALIZATION_STRATEGY.md)
- [CLI Config Precedence](08_CLI_CONFIG_PRECEDENCE.md)
