---
id: CHG-20260303-mcp-hygiene-automation
status: accepted
owner: unassigned
date: 2026-03-03
summary: Added `scripts/checks/check_mcp_render_contract.py` to render canonical MCP profiles and fail on unresolved `${...}` placeholders or unsafe repo-local `MEMORY_DB_PATH` values.
links:
  spec:
  decision:
ssot_refs: []
---

# MCP Hygiene Automation (CI + Self-Heal + Process Cleanup)

---

## Summary

- Added `scripts/checks/check_mcp_render_contract.py` to render canonical MCP profiles and fail on
  unresolved `${...}` placeholders or unsafe repo-local `MEMORY_DB_PATH` values.

- Added automatic root-pollution migration script
  `scripts/maintenance/heal_mcp_memory_root_pollution.py` that moves root memory DB artifacts into
  `var/tools/mcp/memory/` and logs events in `var/tools/mcp/events.jsonl`.

- Added `scripts/ops/cleanup_mcp_memory_processes.py` to terminate stale memory-MCP processes that
  may hold SQLite handles.

- Wired the new checks/heal flow into policy and CI (`run_policy`, `.gitlab-ci.yml`), and added
  corresponding unit tests and docs updates.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [.gitlab-ci.yml](../../../../.gitlab-ci.yml)
- [.githooks/pre-commit](../../../../.githooks/pre-commit)
- [packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/config.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/config.py)
- [scripts/checks/check_mcp_render_contract.py](../../../../scripts/checks/check_mcp_render_contract.py)
- [scripts/maintenance/heal_mcp_memory_root_pollution.py](../../../../scripts/maintenance/heal_mcp_memory_root_pollution.py)
- [scripts/ops/cleanup_mcp_memory_processes.py](../../../../scripts/ops/cleanup_mcp_memory_processes.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [tools/mcp/README.md](../../../../tools/mcp/README.md)
- [tests/unit/di_effect_tooling/test_mcp_config.py](../../../../tests/unit/di_effect_tooling/test_mcp_config.py)
- [tests/unit/scripts/test_check_mcp_render_contract.py](../../../../tests/unit/scripts/test_check_mcp_render_contract.py)
- [tests/unit/scripts/test_heal_mcp_memory_root_pollution.py](../../../../tests/unit/scripts/test_heal_mcp_memory_root_pollution.py)
- [tests/unit/scripts/test_cleanup_mcp_memory_processes.py](../../../../tests/unit/scripts/test_cleanup_mcp_memory_processes.py)

---

## Spec Delta

- Added mandatory MCP rendered-contract validation and root-memory self-heal mechanics to repo
  hygiene controls.

---

## Risks

- Repositories intentionally relying on unresolved `${...}` placeholders in rendered MCP profiles
  now fail contract checks and must provide concrete values.

- Auto-heal may move prior root files into `var/tools/mcp/memory/recovered/` when canonical target
  files already exist.

---

## Validation

- `python -m pytest tests/unit/di_effect_tooling/test_mcp_config.py -q --no-cov`
- `python -m pytest tests/unit/scripts/test_check_mcp_render_contract.py -q --no-cov`
- `python -m pytest tests/unit/scripts/test_heal_mcp_memory_root_pollution.py -q --no-cov`
- `python -m pytest tests/unit/scripts/test_cleanup_mcp_memory_processes.py -q --no-cov`
- `python -m scripts.checks.check_mcp_render_contract`
- `python -m scripts.maintenance.heal_mcp_memory_root_pollution`
- `python -m scripts.checks.check_root_artifacts`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Keep client MCP configs (`~/.ai/mcp/mcp.json`, `~/.junie/mcp/mcp.json`) on concrete
  `MEMORY_DB_PATH` values under `var/tools/mcp/memory/`.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
