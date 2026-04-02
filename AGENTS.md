# Agent Entry Points

This root file is a neutral activation entrypoint. It points hosts to tracked repository
truth without making any vendor-specific wrapper root canonical.

## Canonical Surfaces

- Core agent workflow rules: [rules/agents/agents.md](rules/agents/agents.md)
- Shared and repo-local tracked skills: [skills/README.md](skills/README.md)
- Machine-readable agent manifest: [docs/\_meta/agent_manifest.json](docs/_meta/agent_manifest.json)
- OpenSpec change workflow and lifecycle guidance: [openspec/changes/README.md](openspec/changes/README.md)
- MCP runtime and bridge guidance: [tools/mcp/README.md](tools/mcp/README.md)

---

## Operating Rules

- Treat official OpenSpec CLI semantics as primary for change lifecycle operations.
- Treat [skills/README.md](skills/README.md) and `skills/<skill>/agents/interface.yaml` as the tracked shared skill layer.
- If a task requires tracked repo changes, create or reuse a linked `task/*` worktree first; keep the primary checkout on `dev` as the coordination and integration root.
- Branch roles are part of the repo contract: `task/*` and `integration/*` stay local-only, and `submit/*` is the only developer-publishable remote branch.
- Do not suggest or perform remote publication of `task/*` or `integration/*`; for remote review use `python -m scripts.git.export_submit_branch task/<task-id> --push`, and for local closure use `python -m scripts.git.closeout_task_branch task/<task-id> [--delete] [--promote-master]`.
- Do not treat `.codex/`, `.claude/`, or any other host-specific root as repository truth; they are optional local consumers only.
- Keep dynamic routing context in proposal facets rather than in vendor-specific bootstrap files.
