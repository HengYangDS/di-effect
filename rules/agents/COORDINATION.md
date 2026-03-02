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
- `var/tools/agents/agents/<agent_id>.json` (heartbeat + optional metadata)
- `var/tools/agents/.lock` (global lock)
- `var/tools/agents/git.lock` (git automation lock)
- Task `files` should be repo-relative with forward slashes (for cross-platform overlap checks).
- Scoring config lives at `.config/tooling/agents/score.toml` (override with `--score-config`).
- Git config lives at `.config/tooling/agents/git.toml` (override with `--git-config`); keep
  long-lived unattended overrides in `.config/tooling/agents/git.unattended.toml`.
- Priority contributes via `priority_weight` in the score config.
- Override the coordination root with `AGENTS_DIR` (environment variable) for shared storage.

---

## Agent identity

- Use unique `AGENT_ID` values across tools/providers (example: `codex-alpha`, `claude-2`).
- Keep the id stable for a session to make claims and logs traceable.
- Recommended pattern: `<provider>-<session>` (example: `codex-a1`, `claude-b2`, `gptops-3`).
- Optional metadata: set `AGENT_PROVIDER`, `AGENT_MODEL`, `AGENT_CAPABILITIES` to enrich heartbeat
  files for cross-provider visibility.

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
- `4` = urgent, address within 5 business days
- `5` = critical, blocker's blocker

---

## Lease policy

- Default TTL: 120 minutes. A claim is stale when its lock mtime exceeds TTL.
- Takeover requires `--force` and is only allowed when stale.

---

## Quickstart

1. Set `AGENT_ID` (env) or pass `--agent`.
1. `python -m di_effect_cli.agents.cli init`
1. `python -m di_effect_cli.agents.cli task add task-1 "Describe the task"`
1. `python -m di_effect_cli.agents.cli claim task-1`
1. `python -m di_effect_cli.agents.cli note "Started work" --task task-1`
1. `python -m di_effect_cli.agents.cli release task-1 --status done`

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
- `commit` (safe git commit with policy guardrails)
- `watch`
- `autopilot`

---

## Automation

- `doctor`: health checks and suggestions (supports `--json`/`--json-lines`).
- `focus`: recommend a next task; add `--claim` to auto-claim; `--json`/`--json-lines` for machine
  output.
- `doctor --json-lines`: emit JSONL (single-line JSON) summary output.
- `focus --json-lines`: emit JSONL (single-line JSON) recommended task output.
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
- `commit`: policy-aware git commit (and optional push) with task/claim guardrails, file limits, and
  branch strategy.
- `commit --plan --json`: output a machine-readable commit plan without writing to git.
- `commit --json`: output a machine-readable success record after committing.
- `commit --json-lines`: emit JSONL (single-line JSON) for machine parsers.
- `commit --error-only`: emit JSON only on errors (use with `--json` or `--json-lines`).
- `commit --json-tag <tag>`: add a stable tag field to JSON output for routing.
- Automation integrations should prefer `--json-lines` to avoid pretty-printed JSON.
- `autopilot --auto-commit`: optionally auto-commit (and auto-push) when configured in
  `.config/tooling/agents/git.toml`.
- `autopilot --auto-commit-plan`: emit commit plans (JSON) without writing to git; suppresses
  non-JSON output for machine consumption.
- `autopilot --json-lines`: emit only JSONL output and suppress human-readable logs.
- `autopilot --json-tag <tag>`: pass `tag` into commit JSON output.

Example output (`commit --plan --json`):

```json
{
  "agent_id": "codex-alpha",
  "task_id": "task-42",
  "status": "now",
  "scope": "core",
  "priority": 2,
  "ok": true,
  "plan": true,
  "files": ["packages/di-effect-core/src/di_effect_core/example.py"],
  "total_lines": 18,
  "branch": "agents/codex-alpha",
  "message": {
    "subject": "chore(core): task-42 | Align example output",
    "body": ""
  },
  "push": false
}
```

---

## Git automation

Design goals: safe multi-agent commits, minimal conflicts, predictable cadence.

- Guardrails: requires active claim by default (`require_claim`); refuses staged changes when
  `require_index_clean` is true; refuses unrelated changes when `require_clean` is true unless
  `auto_include_unrelated` is enabled (auto-expands commit candidates); enforces `max_files` and
  `max_lines` per commit; blocks untracked files unless `allow_untracked` or
  `auto_include_untracked` is true.
- Branching: `branch_strategy=agent` -> `agents/<agent_id>`; `branch_strategy=task` ->
  `agents/<task_id>`; `branch_strategy=none` -> current branch.
- Cadence: auto-commit is gated by `enabled=true` and `auto_commit=true`; `auto_commit_plan=true`
  emits JSON plans only; `commit_on_status` controls eligible task statuses (default:
  now/next/done); `autopilot --auto-commit` runs only when a single claim is active for the agent.
- Multi-agent safety: `git.lock` serializes commit/push to avoid concurrent index/branch races; use
  unique `AGENT_ID` values across providers (Codex/Claude/etc.) and prefer separate branches.

---

## Unattended Inclusion Policy

- Multi-agent unattended runs include unrelated and untracked changes by default.
- Enforce via `.config/tooling/agents/git.toml` or
  `.config/tooling/agents/git.unattended.toml`:
  - `auto_include_unrelated=true`
  - `auto_include_untracked=true`
  - `allow_untracked=true` (optional if `auto_include_untracked` is enabled)
  - `max_files`/`max_lines` sized for batch work
- When enabled, agents do not prompt for inclusion; they only log assumptions when scope is
  ambiguous or outside approved boundaries.

---

## Reset

- Delete `var/tools/agents/claims/*` and `var/tools/agents/events.log`, then run `init`.
