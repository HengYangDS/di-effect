# Agentic Git Policy Profiles

This folder provides mode-specific git policy templates for agentic workflows.

- `interactive.toml`: strict local development profile.
- `supervised.toml`: agent execution with human release oversight.
- `unattended.toml`: scheduled automation with bounded autonomous inclusion.

Use a profile with `--git-config`:

```bash
python -m scripts.run.run_agentic_workflow --profile standard --git-config .config/tooling/agents/profiles/supervised.toml
python -m di_effect_cli.agents.cli autopilot --json-lines --git-config .config/tooling/agents/profiles/unattended.toml
```

Keep `git.unattended.toml` aligned with `profiles/unattended.toml` if both are used.
