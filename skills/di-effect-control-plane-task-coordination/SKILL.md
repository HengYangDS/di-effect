---
name: di-effect-control-plane-task-coordination
description: Coordinate multi-agent task execution in di-effect using control-plane task board, leases, notes, and safe commit workflow. Use when tasks require lease-acquire/lease-release lifecycle control, heartbeat maintenance, focus recommendations, autopilot, or policy-aware commit planning under var/tools/control_plane/.
---

# DI Effect Control Plane Task Coordination

---

## Overview

Use this skill to run reliable task coordination flows with `di-effect control-plane` while
preserving single-owner leases and auditable history.

---

## Workflow

1. Initialize identity and board context.
1. Set a stable `AGENT_ID` for the session and mirror it via `--agent` on command calls.
1. Ensure control-plane task state exists before task actions.
1. Acquire work leases explicitly.
1. Add/update task metadata, then acquire the target task lease.
1. Keep one active lease unless the task model requires otherwise.
1. Keep leases healthy during execution.
1. Add notes for milestones and assumptions.
1. Refresh lease TTL during longer runs.
1. Use `status`, `doctor`, or `focus --explain` before mutating leases when board state looks
   inconsistent.
1. Release and record closure.
1. Release with explicit status (`done`, `blocked`, or equivalent workflow state).
1. Keep board state synchronized if files or priorities changed.
1. Use commit guardrails when needed.
1. Prefer `commit --plan` before `commit` execution.
1. Keep commit scope aligned with the leased task and configured guardrails.

---

## Identity Contract

- Treat agent identity as mandatory for lease-acquire/lease-release/autopilot flows.
- Use one canonical id per execution session (example: `agent-batch-executor`).
- In shell sessions:

  - Bash: `export AGENT_ID=agent-batch-executor`
  - PowerShell: `$env:AGENT_ID = "agent-batch-executor"`

- In non-persistent runtimes (IDE helpers, wrappers), always pass `--agent agent-batch-executor`.

---

## Decision Rules

- If work is single-agent and non-board-based, use `$di-effect-code-change-implementation` directly.
- If control-plane storage appears inconsistent, run doctor/status before modifying leases.
- If commit guardrails reject scope, fix task file mappings rather than bypassing protocol.
- Do not acquire a second active task unless the role matrix or user explicitly assigns independent
  ownership for both slices.

---

## References

- Agent coordination command patterns:
  [references/control_plane_command_reference.md][skill-control-plane-command-reference]

[skill-control-plane-command-reference]: references/control_plane_command_reference.md
