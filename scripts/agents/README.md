# ACP-2 Agent Modules

Purpose: Keep coordination tooling small, testable, and easy to extend.

## Layout

- Entry points: `agent.py` (bootstrap), `cli.py` (Typer CLI).
- Command handlers: `packages/di-effect-cli/src/di_effect_cli/agents/commands/*`.
- Core services: `packages/di-effect-cli/src/di_effect_cli/agents/core/*`.

---

## Data

- See `rules/agents/COORDINATION.md` for the data layout and protocol rules.
