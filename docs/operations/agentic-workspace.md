# Agentic Team Workspace

- **Status**: Active
- **Last Updated**: 2026-03-30
- **Reference map**: [Docs Index](../README.md)

Purpose: define the local-first best-practice pattern for "you + multiple agents" using JetBrains,
MCP, Skills, and YouTrack with minimal manual setup.

## First Principles

1. Chats are executors, not state stores.
1. Source of truth must live outside chat in trackable systems (`YouTrack + repo artifacts`).
1. Every `done` needs evidence (commit/test/doc/output path).
1. Roles are isolated by responsibility and required MCP tools.
1. Bootstrap must be reproducible across projects.

---

## Runtime Architecture

1. YouTrack (Docker local): issue status lifecycle and audit trail.
1. MCP profiles:
   `agentic-team`（youtrack 主控）/ `agentic-team-gitlab`（gitlab 适配链路）。
1. Skills: reusable operating procedures ([`skills/README.md`](../../skills/README.md)).
1. Role matrix runtime file: `var/tools/agents/team/role-matrix.json`.

---

## One-Command Bootstrap

```bash
python -m scripts.ops.bootstrap_agentic_team_workspace --mcp-profile agentic-team --work-provider youtrack
```

GitLab 适配链路：

```bash
python -m scripts.ops.bootstrap_agentic_team_workspace --mcp-profile agentic-team-gitlab --work-provider gitlab
```

Bootstrap implementation:
[`scripts/ops/bootstrap_agentic_team_workspace.py`](../../scripts/ops/bootstrap_agentic_team_workspace.py)

Bootstrap performs:

1. Start local YouTrack stack
   ([`tools/youtrack/docker-compose.youtrack.yml`](../../tools/youtrack/docker-compose.youtrack.yml)).
1. Install MCP profile by provider (`agentic-team` or `agentic-team-gitlab`).
1. Run MCP gates (`plan/edit/validate/release`).
1. Generate runtime role matrix from template.
1. Optionally install curated skills from `openai/skills`.

---

## Porting to Other Projects

1. Copy these paths into target repo:
   [`tools/youtrack/docker-compose.youtrack.yml`](../../tools/youtrack/docker-compose.youtrack.yml),
   [`.config/tooling/agents/team/README.md`](../../.config/tooling/agents/team/README.md), and
   [`scripts/ops/bootstrap_agentic_team_workspace.py`](../../scripts/ops/bootstrap_agentic_team_workspace.py).
1. Keep role template + skill list project-specific.
1. Keep MCP profile naming family stable (`agentic-team*`) for workflow portability.
1. Re-run bootstrap in new repo root.

---

## Minimal Operating Discipline

1. Start each task by binding to a YouTrack issue.
1. Update issue state only with evidence payload attached.
1. Reopen instead of silently editing done items.
1. Review blocked items with explicit unblock condition and owner.
