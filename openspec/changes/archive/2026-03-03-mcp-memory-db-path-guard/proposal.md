---
id: CHG-20260303-mcp-memory-db-path-guard
status: accepted
owner: unassigned
date: 2026-03-03
summary: Added a default `MEMORY_DB_PATH` template variable so rendered MCP configs resolve `memory-local` storage into `var/tools/mcp/memory/memory.db`.
links:
  spec:
  decision:
ssot_refs: []
---

# Harden MCP Memory DB Path and Root Artifact Guard

---

## Summary

- Added a default `MEMORY_DB_PATH` template variable so rendered MCP configs resolve
  `memory-local` storage into `var/tools/mcp/memory/memory.db`.

- Added install-time validation to fail fast when rendered MCP payloads still contain unresolved
  `${...}` placeholders.

- Extended root artifact policy checks to flag root-level SQLite state files and
  `*MEMORY_DB_PATH*` pollution artifacts.

- Updated MCP and scripts documentation to describe the new guardrails.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/config.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/config.py)
- [packages/di-effect-tooling/src/di_effect_tooling/mcp/cli.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/cli.py)
- [scripts/checks/check_root_artifacts.py](../../../../scripts/checks/check_root_artifacts.py)
- [scripts/smoke/smoke_artifact_hygiene.py](../../../../scripts/smoke/smoke_artifact_hygiene.py)
- [tests/unit/di_effect_tooling/test_mcp_config.py](../../../../tests/unit/di_effect_tooling/test_mcp_config.py)
- [tests/unit/di_effect_tooling/test_mcp_cli.py](../../../../tests/unit/di_effect_tooling/test_mcp_cli.py)
- [tests/unit/scripts/test_check_root_artifacts.py](../../../../tests/unit/scripts/test_check_root_artifacts.py)
- [tools/mcp/README.md](../../../../tools/mcp/README.md)
- [scripts/README.md](../../../../scripts/README.md)

---

## Spec Delta

- Added runtime guardrails for unresolved MCP template placeholders and root-level SQLite artifact
  pollution.

---

## Risks

- Repositories that intentionally rely on unresolved `${...}` placeholders during `mcp install`
  will now fail fast and must provide concrete values.

---

## Validation

- `python -m pytest tests/unit/di_effect_tooling/test_mcp_cli.py -q --no-cov`
- `python -m pytest tests/unit/di_effect_tooling/test_mcp_config.py -q --no-cov`
- `python -m pytest tests/unit/scripts/test_check_root_artifacts.py -q --no-cov`
- `python -m scripts.checks.check_root_artifacts`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Ensure client MCP config renders `MEMORY_DB_PATH` to a concrete path under `var/tools/mcp/`.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
