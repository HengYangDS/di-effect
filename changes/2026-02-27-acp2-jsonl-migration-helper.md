# ACP-2 JSONL Output and Config Migration Helper

## Date

2026-02-27

---

## Summary

- Added JSONL output mode for ACP-2 commit/autopilot automation.
- Added JSONL output mode for ACP-2 doctor/focus output.
- Added a legacy ACP-2 config migration helper (JSON -> TOML).
- Refactored ACP-2 CLI internals into helper/command modules for maintainability.
- Split ACP-2 commit automation into a dedicated command module.
- Documented commit plan JSON output and added a runbook entry for migration.

---

## Impacted Modules

- `scripts/agents/agent.py`
- `scripts/agents/cli.py`
- `scripts/agents/commands/commit.py`
- `scripts/agents/commands/diagnostics.py`
- `scripts/agents/commands/runtime.py`
- `scripts/agents/commands/tasks.py`
- `scripts/agents/core/config.py`
- `rules/agents/COORDINATION.md`
- `scripts/maintenance/migrate_agent_configs.py`
- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`

---

## Spec Delta

- ACP-2 commit/autopilot/doctor/focus now support `--json-lines` for JSONL output.

---

## Risks

- Existing TOML configs may differ from legacy JSON; use `--overwrite` only after review.

---

## Validation

- python -m ruff check scripts/agents/agent.py scripts/agents/cli.py scripts/agents/commands
  scripts/agents/core
- python -m scripts.checks.check_cli_config

---

## Migration Notes

- `python -m scripts.maintenance.migrate_agent_configs --check` to see pending migrations.
- Drop `--check` to apply; add `--keep-source` to retain JSON files.
