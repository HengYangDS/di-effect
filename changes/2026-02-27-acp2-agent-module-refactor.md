# ACP-2 Agent Module Refactor

## Date

2026-02-27

---

## Summary

- Split ACP-2 agent CLI into focused modules under `scripts/agents/`.
- Kept command behavior intact while isolating config, state, and runtime helpers.
- Added a local README for the new module layout.

---

## Impacted Modules

- `scripts/agents/agent.py`
- `scripts/agents/cli.py`
- `scripts/agents/commands/claims.py`
- `scripts/agents/commands/commit.py`
- `scripts/agents/commands/diagnostics.py`
- `scripts/agents/commands/runtime.py`
- `scripts/agents/commands/tasks.py`
- `scripts/agents/core/board.py`
- `scripts/agents/core/claims.py`
- `scripts/agents/core/config.py`
- `scripts/agents/core/constants.py`
- `scripts/agents/core/events.py`
- `scripts/agents/core/files.py`
- `scripts/agents/core/git.py`
- `scripts/agents/core/lock.py`
- `scripts/agents/core/paths.py`
- `scripts/agents/core/presence.py`
- `scripts/agents/core/score.py`
- `scripts/agents/core/state.py`
- `scripts/agents/core/time.py`
- `scripts/agents/core/utils.py`
- `scripts/agents/README.md`

---

## Spec Delta

- None (behavior preserved; structure refactor only).

---

## Risks

- Module boundaries may require minor import updates in downstream scripts.

---

## Validation

- python -m ruff check scripts/agents
- python -m scripts.checks.check_cli_config
- python -m scripts.checks.check_cli_smoke
