# Agentic Git Policy Profiles

This folder provides mode-specific git policy templates for agentic workflows.

- [`interactive.toml`](interactive.toml): strict local development profile.
- [`supervised.toml`](supervised.toml): agent execution with human release oversight.
- [`unattended.toml`](unattended.toml): scheduled automation with bounded autonomous inclusion.
- [`docs-governance-batch.toml`](docs-governance-batch.toml): manual docs/governance batch
  profile with larger bounded commit budgets.

Use a profile with `--git-config`:

```bash
python -m scripts.run.run_agentic_workflow --profile standard --git-config .config/tooling/agents/profiles/supervised.toml
python -m di_effect_cli.agents.cli autopilot --json-lines --git-config .config/tooling/agents/profiles/unattended.toml
python -m di_effect_cli.agents.cli commit --plan --git-config .config/tooling/agents/profiles/docs-governance-batch.toml
```

Workflow entrypoints:
[`scripts/run/run_agentic_workflow.py`](../../../../scripts/run/run_agentic_workflow.py) and
[`packages/di-effect-cli/src/di_effect_cli/agents/cli.py`](../../../../packages/di-effect-cli/src/di_effect_cli/agents/cli.py)

Keep [`.config/tooling/agents/git.unattended.toml`](../git.unattended.toml) aligned with
[`.config/tooling/agents/profiles/unattended.toml`](unattended.toml) if both are used.
