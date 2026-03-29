---
name: di-effect-control-plane-coordination
description: Coordinate multi-agent task execution in di-effect using control-plane task board, claims, notes, and safe commit workflow. Use when tasks require claim/release lifecycle control, heartbeat maintenance, focus recommendations, autopilot, or policy-aware commit planning under var/tools/agents/.
---

# di-effect Control-Plane Coordination

---

## Overview

Use this skill to run reliable task coordination flows with `python -m di_effect_cli.agents.cli`
while preserving single-owner claims and auditable history.

---

## Workflow

1. Initialize identity and board context.
1. Set a stable `AGENT_ID` for the session and mirror it via `--agent` on command calls.
1. Ensure control-plane task state exists before task actions.
1. Claim work explicitly.
1. Add/update task metadata, then claim target task.
1. Keep one active claim unless the task model requires otherwise.
1. Keep claims healthy during execution.
1. Add notes for milestones and assumptions.
1. Refresh claim TTL during longer runs.
1. Release and record closure.
1. Release with explicit status (`done`, `blocked`, or equivalent workflow state).
1. Keep board state synchronized if files or priorities changed.
1. Use commit guardrails when needed.
1. Prefer `commit --plan` before `commit` execution.
1. Keep commit scope aligned with claimed task and configured guardrails.

---

## Identity Contract

- Treat agent identity as mandatory for claim/release/autopilot flows.
- Use one canonical id per execution session (example: `agent-batch-executor`).
- In shell sessions:

  - Bash: `export AGENT_ID=agent-batch-executor`
  - PowerShell: `$env:AGENT_ID = "agent-batch-executor"`

- In non-persistent runtimes (IDE helpers, wrappers), always pass `--agent agent-batch-executor`.

---

## Decision Rules

- If work is single-agent and non-board-based, use `$di-effect-feature-delivery` directly.
- If control-plane storage appears inconsistent, run doctor/status before modifying claims.
- If commit guardrails reject scope, fix task file mappings rather than bypassing protocol.

---

## References

- Agent coordination command patterns:
  [references/control_plane_command_reference.md](references/control_plane_command_reference.md)
