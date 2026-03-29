---
id: CHG-20260225-resource-uri-migration
status: accepted
owner: unassigned
date: 2026-02-25
summary: Remove deprecated SQL/DDB path metadata keys in favor of `resource.uri` + `resource.type`.
links:
  spec:
  decision:
ssot_refs: []
---

# Resource URI Migration (SQL/DolphinDB Scripts)

---

## Summary

- Remove deprecated SQL/DDB path metadata keys in favor of `resource.uri` + `resource.type`.
- Add a policy gate that blocks literal script-path keys and hard-coded SQL/DDB paths.
- Resolve resource URIs for SQL execution and DolphinDB specs via registry-backed packs.
- Extend fallback resolution for single-segment SQL and DDB paths with test coverage.
- Add registry/lock generator and URI lint to keep `res://` references aligned with packs.
- Add resource schema validation for pack manifests, registry, and lock files.
- Add external pack source support, audit logging, and per-resource metadata overrides.
- Expand resource tooling (pack init, metadata, pack sources, audit, health).
- Gate pack-relative resolution behind an explicit env flag.
- Enforce strict resource resolution in policy/tests and CI templates.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-db/src/di_effect_db/sql.py](../../../../packages/di-effect-db/src/di_effect_db/sql.py)
- [packages/di-effect-data/src/di_effect_data/io_spec/dolphindb.py](../../../../packages/di-effect-data/src/di_effect_data/io_spec/dolphindb.py)
- [packages/di-effect-dataeng/src/di_effect_dataeng/io_connectors/duckdb.py](../../../../packages/di-effect-dataeng/src/di_effect_dataeng/io_connectors/duckdb.py)
- [packages/di-effect-dataeng/src/di_effect_dataeng/io_connectors/rdbms.py](../../../../packages/di-effect-dataeng/src/di_effect_dataeng/io_connectors/rdbms.py)
- [scripts/checks/check_script_literals.py](../../../../scripts/checks/check_script_literals.py)
- [resources/registry/resources.json](../../../../resources/registry/resources.json)
- [resources/packs/examples/scripts/\*\*](../../../../resources/packs/examples/scripts)
- `docs/ssot/guides/data-platform/metadata-policy.md`
- `packages/di-effect-db/src/di_effect_db/script_paths.py` (removed)
- [scripts/generate/generate_resource_registry.py](../../../../scripts/generate/generate_resource_registry.py)
- [scripts/checks/check_resource_uris.py](../../../../scripts/checks/check_resource_uris.py)
- [scripts/checks/check_resource_schema.py](../../../../scripts/checks/check_resource_schema.py)
- [scripts/generate/resource_tool.py](../../../../scripts/generate/resource_tool.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [scripts/run/run_tests.py](../../../../scripts/run/run_tests.py)
- [packages/di-effect-stdlib/src/di_effect_stdlib/resources/resolver.py](../../../../packages/di-effect-stdlib/src/di_effect_stdlib/resources/resolver.py)
- [.config/ci/github-actions.yml.template](../../../../.config/ci/github-actions.yml.template)
- [.config/ci/gitlab-ci.yml.template](../../../../.config/ci/gitlab-ci.yml.template)
- [resources/README.md](../../../../resources/README.md)
- [resources/locks/release.lock.json](../../../../resources/locks/release.lock.json)
- [resources/pack-sources.toml](../../../../resources/pack-sources.toml)
- [resources/schema/resource-lock.schema.json](../../../../resources/schema/resource-lock.schema.json)
- [resources/schema/resource-metadata.schema.json](../../../../resources/schema/resource-metadata.schema.json)
- [resources/schema/resource-pack-sources.schema.json](../../../../resources/schema/resource-pack-sources.schema.json)

---

## Spec Delta

- None.

---

## Risks

- Pipelines still using deprecated SQL/DDB path keys will fail CI due to the script-literal gate.

---

## Validation

- `python -m scripts.checks.check_script_literals`
- `python -m scripts.run.run_policy`
- `python -m scripts.generate.generate_resource_registry --check`
- `python -m scripts.checks.check_resource_schema`
- `python -m scripts.checks.check_resource_uris`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Use `resource.uri` with `res://<pack>/<path>@<version>` and set `resource.type` to `sql` or `ddb`.
- Keep SQL/DDB params unchanged; only the script locator changes.
- See the checklist in `docs/ssot/guides/data-platform/metadata-policy.md`.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
