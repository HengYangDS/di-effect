# Agentic Git Policy Profiles

This folder provides mode-specific git policy templates for agentic workflows.

- [`interactive.toml`](interactive.toml): strict local development profile.
- [`supervised.toml`](supervised.toml): agent execution with human release oversight.
- [`unattended.toml`](unattended.toml): scheduled automation with bounded autonomous inclusion.
- [`docs-governance-batch.toml`](docs-governance-batch.toml): manual docs/governance batch profile
  with larger bounded commit budgets.

Use a profile with `--git-config`:

```bash
di-effect repo workflow agentic --profile standard --mcp-profile agentic-memory --work-provider control_plane --git-config .config/tooling/control_plane/profiles/supervised.toml
di-effect control-plane --agent "$AGENT_ID" autopilot --max-cycles 1 --max-leases 1 --json-lines --git-config .config/tooling/control_plane/profiles/unattended.toml
di-effect control-plane commit --plan --git-config .config/tooling/control_plane/profiles/docs-governance-batch.toml
```

Workflow entrypoints: `packages/di-effect-tooling/src/di_effect_tooling/workflow/execution`
`agentic_workflow.py` ([implementation][implementation-agentic-workflow]) and
[`packages/di-effect-cli/src/di_effect_cli/control_plane/__main__.py`][implementation-main]

Keep [`.config/tooling/control_plane/git.unattended.toml`](../git.unattended.toml) aligned with
[`.config/tooling/control_plane/profiles/unattended.toml`](unattended.toml) if both are used.

[implementation-agentic-workflow]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/agentic_workflow.py
[implementation-main]: ../../../../packages/di-effect-cli/src/di_effect_cli/control_plane/__main__.py
