# Agentic Team Workspace

- **Status**: Active
- **Last Updated**: 2026-03-30
- **Reference map**: [Docs Index](../README.md)

Purpose: define the local-first best-practice pattern for "you + multiple agents" using JetBrains,
MCP, Skills, task worktrees, and provider-neutral collaboration with minimal manual setup.

## First Principles

1. Chats are executors, not state stores.
1. Source of truth must live outside chat in trackable systems (`Chronicle + owner surfaces`).
1. Every `done` needs evidence (commit/test/doc/output path).
1. Roles are isolated by responsibility and required MCP tools.
1. Bootstrap must be reproducible across projects.

______________________________________________________________________

## Runtime Architecture

1. Repo-local control plane + task worktrees: default local execution and coordination authority.
1. MCP profiles:
   `agentic-memory`（local default）/ `agentic-team-gitlab`（gitlab projection）/ `agentic-team`
   （youtrack compatibility residue）。
1. Skills: reusable operating procedures ([`skills/README.md`](../../skills/README.md)).
1. Role matrix runtime file: `var/tools/agents/team/role-matrix.json`.

______________________________________________________________________

## One-Command Bootstrap

```bash
python -m scripts.ops.bootstrap_agentic_team_workspace --mcp-profile agentic-memory --work-provider control_plane
```

GitLab projection 链路：

```bash
python -m scripts.ops.bootstrap_agentic_team_workspace --mcp-profile agentic-team-gitlab --work-provider gitlab
```

YouTrack compatibility residue:

```bash
python -m scripts.ops.bootstrap_agentic_team_workspace --mcp-profile agentic-team --work-provider youtrack
```

Bootstrap implementation:
[`scripts/ops/bootstrap_agentic_team_workspace.py`](../../scripts/ops/bootstrap_agentic_team_workspace.py)

Bootstrap performs:

1. Start compatibility provider runtime only when that provider needs a local stack.
1. Install MCP profile by execution shape (`agentic-memory`, `agentic-team-gitlab`, or
   compatibility `agentic-team`).
1. Run MCP gates (`plan/edit/validate/release`).
1. Generate runtime role matrix from template.
1. Optionally install curated skills from `openai/skills`.

______________________________________________________________________

## Porting to Other Projects

1. Copy these paths into target repo:
   [`.config/tooling/agents/team/README.md`](../../.config/tooling/agents/team/README.md) and
   [`scripts/ops/bootstrap_agentic_team_workspace.py`](../../scripts/ops/bootstrap_agentic_team_workspace.py).
1. Copy compatibility provider runtime assets only when the target repo actually needs them.
1. Keep role template + skill list project-specific.
1. Keep one provider-neutral local profile plus explicit projection/compatibility profiles.
1. Re-run bootstrap in new repo root.

______________________________________________________________________

## Minimal Operating Discipline

1. Start each task from a tracked task worktree plus persisted context refs.
1. Update the canonical local control plane first; project outward only when needed.
1. Reopen instead of silently editing done items.
1. Review blocked items with explicit unblock condition and owner.
