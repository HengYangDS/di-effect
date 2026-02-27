# ACP-2 Agent Modules

Purpose: Keep coordination tooling small, testable, and easy to extend.

## Layout

- Entry points: `agent.py` (bootstrap), `cli.py` (Typer CLI).
- Commands: `commands/tasks.py`, `commands/claims.py`, `commands/diagnostics.py`,
  `commands/runtime.py`, `commands/commit.py`.
- Core services: `core/events.py`, `core/paths.py`, `core/lock.py`, `core/state.py`,
  `core/claims.py`, `core/score.py`, `core/board.py`, `core/presence.py`.
- Utilities: `core/constants.py`, `core/time.py`, `core/config.py`, `core/files.py`, `core/git.py`,
  `core/utils.py`.

---

## Data

- See `rules/agents/COORDINATION.md` for the data layout and protocol rules.
