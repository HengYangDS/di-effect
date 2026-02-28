# ACP-2 Agent Modules

Purpose: Keep coordination tooling small, testable, and designed for extension.

## Layout

- Entry points: `agent.py` (bootstrap), `cli.py` (Typer CLI).
- Command handlers: `packages/di-effect-cli/src/di_effect_cli/agents/commands/*`.
- State helpers: `packages/di-effect-cli/src/di_effect_cli/agents/state/*`.
- IO helpers: `packages/di-effect-cli/src/di_effect_cli/agents/io/*`.
- Git helpers: `packages/di-effect-cli/src/di_effect_cli/agents/git/*`.
- Config/constants: `packages/di-effect-cli/src/di_effect_cli/agents/config.py` and `constants.py`.

---

## Data

- See `rules/agents/COORDINATION.md` for the data layout and protocol rules.
