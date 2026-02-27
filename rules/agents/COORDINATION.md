# Agent Coordination (ACP-2)

Purpose: Provide a single, durable coordination protocol for multi-agent work.

## Goals

- Single shared truth for task state.
- Exclusive ownership to prevent conflicts.
- Append-only history for audit and recovery.
- Low friction, cross-platform workflow.

---

## Invariants

- `events.log` is the single source of truth. Do not edit by hand.
- `board.md` is a generated view. It can be regenerated at any time.
- `claims/*.lock` are leases; at most one active claim per task id.

---

## Data layout (gitignored)

- `var/tools/agents/events.log` (SSOT, JSONL)
- `var/tools/agents/board.md` (generated view)
- `var/tools/agents/claims/<task_id>.lock` (lease files)
- `var/tools/agents/.lock` (global lock)
- Task `files` should be repo-relative with forward slashes (for cross-platform overlap checks).
- Scoring config lives at `.config/agents/score.json` (override with `--score-config`).
- Priority contributes via `priority_weight` in the score config.
- Override the coordination root with `AGENTS_DIR` (environment variable) for shared storage.

---

## Agent identity

- Use unique `AGENT_ID` values across tools/providers (example: `codex-alpha`, `claude-2`).
- Keep the id stable for a session to make claims and logs traceable.
- Recommended pattern: `<provider>-<session>` (example: `codex-a1`, `claude-b2`, `gptops-3`).

---

## Shared storage (multi-machine)

- Prefer a shared filesystem (network drive) and set `AGENTS_DIR` to the same absolute path on all
  machines. This avoids sync conflicts and keeps locks consistent.
- Avoid cloud-sync tools that create conflict copies; if used, ensure only one writer runs at a
  time.
- Keep `AGENTS_DIR` on low-latency storage to minimize lock contention.

---

## Priority scale

Use `priority 0..5` consistently to signal urgency and importance:

- `0` = backlog, no urgency
- `1` = low priority
- `2` = normal priority
- `3` = high priority
- `4` = urgent, address soon
- `5` = critical, blocker's blocker

---

## Lease policy

- Default TTL: 120 minutes. A claim is stale when its lock mtime exceeds TTL.
- Takeover requires `--force` and is only allowed when stale.

---

## Quickstart

1. Set `AGENT_ID` (env) or pass `--agent`.
2. `python scripts/agents/agent.py init`
3. `python scripts/agents/agent.py task add task-1 "Describe the task"`
4. `python scripts/agents/agent.py claim task-1`
5. `python scripts/agents/agent.py note "Started work" --task task-1`
6. `python scripts/agents/agent.py release task-1 --status done`

---

## Core commands

- `init`
- `task add|update`
- `task add|update --files-from-git` (capture changed files from `git status`)
- `task add|update --priority 0..5` (manual priority signal used by scoring)
- `claim`
- `claim --sync-files` (claim + auto-sync `git status` files)
- `move`
- `release`
- `note`
- `sync`
- `status`
- `touch`
- `files` (sync claimed task files; supports `--from-git`)
- `doctor`
- `focus`
- `pulse`
- `watch`
- `autopilot`

---

## Automation

- `doctor`: health checks and suggestions (supports `--json`).
- `focus`: recommend a next task; add `--claim` to auto-claim; `--json` for machine output.
- `focus --explain` prints scoring reasons.
- `pulse`: refresh all claims for an agent (use before long runs).
- `watch`: periodic automation loop (pulse/doctor/focus/board) for hands-free coordination. Add
  `--quiet` to suppress normal output and only emit warnings. `--daemon` enables quiet mode and
  defaults to pulse+doctor when no automation flags are set.
- `files`: sync claimed task files; default uses `git status`. Use `--task` when multiple claims.
  Use `--no-from-git` to skip git status and `--all` to update all claims (manual files only).
- `autopilot`: hands-free mode that keeps claims alive, auto-claims the best next task, and syncs
  files from `git status` (set `--no-sync-files` to disable). Use `--auto-release-idle` with
  `--release-after-min` and `--release-status` to auto-release idle tasks when git is clean.

---

## Reset

- Delete `var/tools/agents/claims/*` and `var/tools/agents/events.log`, then run `init`.

---

## Legacy note

- ACP-1 (`var/agents/*` with board/log) is deprecated. Use ACP-2 only.
