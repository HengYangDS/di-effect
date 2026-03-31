# Agent Coordination (Control Plane)

Purpose: Define the durable orchestration protocol for multi-agent work when Human interacts in the
IDE, `OpenSpec` owns normative change modeling, and `YouTrack` is the policy target for executable
task state.

---

## Goals

- Keep a single orchestration owner (`coordinator`) and prevent parallel PM/control loops.
- Preserve `OpenSpec -> YouTrack -> delivery/runtime/knowledge` ordering.
- Use role-scoped seat claims to prevent overlap.
- Preserve durable auditability without promoting local runtime state into pseudo-SSOT.

---

## Invariants

- Human interacts through IDE Agent surfaces; Human is not the default `YouTrack` front door.
- `OpenSpec` change modeling happens before `YouTrack` execution modeling.
- `YouTrack` is the policy authority for executable task state when the external work-tracking
  channel is configured and exercised.
- `python -m di_effect_cli.agents.cli` currently runs local-first against `var/tools/agents/*`;
  unless an explicit provider-backed projection or mirror step runs, local CLI activity does not
  imply direct `YouTrack` mutation.
- Provider-backed projection stays opt-in and explicit. Use tracked work-tracking scripts such as
  `python -m scripts.run.run_work_tracking_state_mirror`, or the narrower
  `python -m di_effect_cli.agents.cli project` surface, when local runtime state must be mirrored
  into `YouTrack`; do not assume `task`, `claim`, `release`, or `note` mutate external providers.
- `var/tools/agents/*` is always an auxiliary runtime coordination surface relative to policy SSOT;
  for the current local CLI entrypoint it is also the mutation plane that must advertise alignment
  or drift versus the configured authority.
- `board.md` is a generated local view. It can be regenerated at any time.
- `claims/*.lock` are leases for local runtime coordination; at most one active claim per task id.

---

## Control-plane ordering

1. Human intent enters through IDE chat.
1. `coordinator` translates intent into `OpenSpec` change artifacts.
1. Only after `OpenSpec` is executable-ready may work be projected into `YouTrack`.
1. Worker seats claim role-scoped `YouTrack` tasks.
1. Local `var/tools/agents/*` state exists only to support runtime automation, lease handling,
   telemetry, and convenience views; when an entrypoint still mutates local runtime first, it must
   surface that split explicitly instead of pretending external projection already happened.
1. For the local-first `agents` CLI, external authority writes happen only through the explicit
   projection surface (`project` or the tracked mirror script), never as hidden side effects of
   local task lifecycle commands.

---

## Seat model: 1 Human + 1 Coordinator + 6 Core + 2 Expansion

### Coordinator Agent

The coordinator is the **sole orchestration center**. It handles:

- **Intake**: receive Human intent from IDE chat.
- **Clarify**: disambiguate scope, priority, acceptance criteria.
- **Model**: create or update `OpenSpec` change (proposal + tasks + spec delta + conditional design).
- **Project**: translate `OpenSpec` change into `YouTrack` parent issue + role-scoped subtasks.
- **Dispatch**: assign subtasks to appropriate seats via `YouTrack`.
- **Gate**: verify each seat's closure artifact before proceeding.
- **Synthesize**: aggregate evidence, update `OpenSpec verify`, push `OpenSpec archive`.
- **Close**: mark `YouTrack` parent done, report result to Human in IDE.

The coordinator does **not** own any professional closure artifact. It owns orchestration only.

### 6 Core Worker Seats (always available)

| Seat        | Closure Artifact                                  | Primary System  | Not Responsible For            |
| ----------- | ------------------------------------------------- | --------------- | ------------------------------ |
| `spec`      | `proposal.md` + delta spec + acceptance semantics | OpenSpec        | Architecture design, code      |
| `design`    | `design.md` + ADR/DEC impact + boundary decisions | OpenSpec        | Priority, implementation       |
| `build`     | Code / config patch set                           | GitLab (branch) | Spec authority, test authority |
| `verify`    | Test evidence + acceptance verdict                | CI / runtime    | Code changes, release ops      |
| `ship`      | MR + pipeline + merge + release linkage           | GitLab          | Runtime verification, docs     |
| `knowledge` | DocOS diff + canonical docs + registry/catalog    | DocOS           | Spec authority, execution      |

### 2 Expansion Seats (activated by risk/complexity)

| Seat    | Closure Artifact                              | Activation Condition                         |
| ------- | --------------------------------------------- | -------------------------------------------- |
| `guard` | Policy / risk / compliance verdict            | Cross-boundary, security, compliance, risk   |
| `run`   | Runtime evidence / smoke / operational report | Production-facing, runtime-sensitive changes |

### Activation rules

- **Small change** (single-package, no architecture impact): `spec + build + verify + ship + knowledge` (5 seats).
- **Standard change**: all 6 core seats.
- **High-risk / cross-boundary**: 6 core + `guard` and/or `run` as needed.
- Not every change requires all 8 seats. Coordinator decides activation based on scope.

---

## OpenSpec → YouTrack projection

When `OpenSpec` change reaches executable-ready state (proposal + tasks + at least one delta spec):

1. Coordinator creates a **YouTrack parent issue** linked to the `OpenSpec` change:

   - Title: `[OpenSpec] <change-name>`
   - Custom field `openspec_change_id`: folder name from
     [`openspec/changes/`](../../openspec/changes/README.md)
   - Description links to the `proposal.md`

1. Coordinator creates **role-scoped subtasks** under the parent for each activated seat:

   - Each subtask carries: `role`, `seat`, `artifact_type`, `depends_on`, `done_evidence_required`
   - Dependency graph follows natural ordering:

     - `spec` → unblocked (first)
     - `design` → depends on `spec` (when activated)
     - `build` → depends on `spec` (and `design` when present)
     - `verify` → depends on `build`
     - `guard` → depends on `build` (when activated)
     - `ship` → depends on `verify` (and `guard` when activated)
     - `run` → depends on `ship` (when activated)
     - `knowledge` → depends on `spec` (can run in parallel with build)

1. Each subtask is only claimable by the matching seat role.

---

## Seat claim contract

Each worker seat follows a uniform claim lifecycle:

### Claim conditions

- Task must be in `YouTrack` with matching `role` field.
- All `depends_on` tasks must be completed or explicitly waived by coordinator.
- Worker must hold at most `max_claims` concurrent tasks (default: 1).

### Delivery conditions

- Worker produces the closure artifact defined for its seat.
- Worker updates the `YouTrack` subtask with artifact references (file paths, MR links, evidence).
- Worker marks the subtask as done.

### Escalation

- If a worker cannot complete, it must notify coordinator with reason.
- Coordinator may reassign, split, or escalate to Human.

### WIP limits

- Default `max_claims = 1` per seat per active change.
- Coordinator may raise to 2 for parallel independent changes.

---

## End-to-end closure flow

```text
Human (IDE) ──► Coordinator
  │
  ├─► OpenSpec: create change (proposal + tasks + spec delta)
  │     └─► spec seat: refine proposal, write acceptance criteria
  │     └─► design seat: write design.md (if needed)
  │
  ├─► YouTrack: project change into parent + subtasks
  │     └─► build seat: implement code
  │     └─► verify seat: test + acceptance verdict
  │     └─► guard seat: risk/compliance verdict (if activated)
  │     └─► ship seat: MR → pipeline → merge
  │     └─► run seat: runtime evidence (if activated)
  │     └─► knowledge seat: update docs/catalog/stable paths
  │
  ├─► Coordinator: aggregate all closure artifacts
  │     └─► OpenSpec verify: confirm all evidence
  │     └─► OpenSpec archive: archive completed change
  │     └─► YouTrack: close parent issue
  │
  └─► IDE: report result to Human
```

---

## Data layout (gitignored)

- `var/tools/agents/events.log` (local append-only runtime ledger, JSONL)
- `var/tools/agents/board.md` (generated local view)
- `var/tools/agents/claims/<task_id>.lock` (local lease files)
- `var/tools/agents/agents/<agent_id>.json` (heartbeat + optional metadata)
- `var/tools/agents/.lock` (global local lock)
- `var/tools/agents/git.lock` (git automation lock)
- Task `files` should be repo-relative with forward slashes (for cross-platform overlap checks).
- Scoring config lives at
  [`.config/tooling/agents/score.toml`](../../.config/tooling/agents/score.toml)
  (override with `--score-config`).
- Git config lives at
  [`.config/tooling/agents/git.toml`](../../.config/tooling/agents/git.toml)
  (override with `--git-config`); keep long-lived unattended overrides in
  [`.config/tooling/agents/git.unattended.toml`](../../.config/tooling/agents/git.unattended.toml).
- Profile templates live under
  [`.config/tooling/agents/profiles/`](../../.config/tooling/agents/profiles/README.md)
  (`interactive`, `supervised`, `unattended`) and are recommended for mode-specific
  `--git-config` selection.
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
1. `python -m di_effect_cli.agents.cli task add task-1 "Describe the task" --scope core`
   `--goal "Deliver scoped change safely" --acceptance "Policy gates pass"`
   `--acceptance "Changed tests pass" --risk-budget medium --responsible-agent-id $AGENT_ID`
1. `python -m di_effect_cli.agents.cli claim task-1`
1. `python -m di_effect_cli.agents.cli note "Started work" --task task-1`
1. `python -m di_effect_cli.agents.cli project` (dry-run authority projection plan)
1. `python -m di_effect_cli.agents.cli release task-1 --status done`

---

## Core commands

- `init`
- `task add|update` (`task add` requires `--goal`, `--acceptance`, `--risk-budget`,
  `--responsible-agent-id`; `task add --status blocked` also requires `--reason`; deprecated
  legacy alias `--owner` remains temporarily accepted for compatibility)
- `task add|update --files-from-git` (capture changed files from `git status`)
- `task add|update --priority 0..5` (manual priority signal used by scoring)
- `claim` (from the primary checkout, materializes or reuses the canonical linked task worktree
  and re-runs there before lease creation)
- `claim` fails closed when the current checkout already carries another active non-stale task
  claim, or when foreign active file overlap lacks a valid shared-file ownership contract.
- New linked task worktrees resolve their default base from authoritative local git refs, not by
  blindly preferring the primary checkout's current local `dev` branch tip.
- `claim --sync-files` (claim + auto-sync `git status` files)
- `move` (`move --status blocked` requires `--reason`)
- `release`
- `note`
- `project` (explicitly mirror local `control_plane` task state into the configured authority
  provider; default is dry-run, `--apply` performs provider mutations)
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

  - JSON summary includes task-state projection counts in `summary.state_projection`.

- `focus`: recommend a next task; add `--claim` to auto-claim; `--json`/`--json-lines` for machine
  output.
- `focus --claim` and `watch --focus-claim` reuse the same linked-worktree claim bootstrap path as
  `claim`.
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

  - Board output includes per-task `projection:` state and top-line task-state projection aggregates.

- `commit`: policy-aware git commit (and optional push) with task/claim guardrails, file limits, and
  branch strategy.
- `commit --plan --json`: output a machine-readable commit plan without writing to git.
- `commit --json`: output a machine-readable success record after committing.
- `commit --json-lines`: emit JSONL (single-line JSON) for machine parsers.
- `commit --error-only`: emit JSON only on errors (use with `--json` or `--json-lines`).
- `commit --json-tag <tag>`: add a stable tag field to JSON output for routing.
- Automation integrations should prefer `--json-lines` to avoid pretty-printed JSON.
- `autopilot --auto-commit`: optionally auto-commit (and auto-push) when configured in
  [`.config/tooling/agents/git.toml`](../../.config/tooling/agents/git.toml).
- `autopilot --auto-commit-plan`: emit commit plans (JSON) without writing to git; suppresses
  non-JSON output for machine consumption.
- `autopilot --json-lines`: emit only JSONL output and suppress human-readable logs.
- `autopilot --json-tag <tag>`: pass `tag` into commit JSON output.

### Automated Flow Best Practices

- Keep `AGENT_ID` stable per session and unique across providers.
- Prefer `max_claims=1` to avoid accidental overlap and commit contention.
- Use machine-readable output (`--json-lines`) for orchestration and telemetry ingestion.
- Run a fast quality gate loop continuously (`policy fast + changed tests + fast docs`).
- Run hardening gates (`policy full + full tests + full docs`) before release cutovers.
- Default to commit planning first; execute commits only when quality gates pass.
- Enable bootstrap-from-git when no task is available to keep single-agent automation productive.
- Use `AGENTS_DIR` (or `--agents-dir`) to isolate state in CI/smoke runs.

### One-Command Workflow

- Quick feedback loop:
  `python -m scripts.run.run_agentic_workflow --profile quick`
- Standard engineering loop:
  `python -m scripts.run.run_agentic_workflow --profile standard`
- Release hardening loop:
  `python -m scripts.run.run_agentic_workflow --profile hardening`
- Execute commit after gates (no push):
  `python -m scripts.run.run_agentic_workflow --profile standard --commit-execute --no-commit-push`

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
- Branching: `branch_strategy=task` -> `task/<task_id>` inside one linked task worktree;
  `branch_strategy=none` -> current branch. The primary checkout stays pinned to `dev` and is not a
  valid execution root for task-branch automation.
- Cadence: auto-commit is gated by `enabled=true` and `auto_commit=true`; `auto_commit_plan=true`
  emits JSON plans only; `commit_on_status` controls eligible task statuses (default:
  now/next/done); `autopilot --auto-commit` runs only when a single claim is active for the agent.
  `autopilot` must run from a linked task worktree; when `python -m scripts.run.run_agentic_workflow`
  starts from the primary checkout, it materializes or reuses one linked task worktree before
  running autopilot or commit steps.
- Multi-agent safety: `git.lock` serializes commit/push to avoid concurrent index/branch races; use
  unique `AGENT_ID` values across providers (Codex/Claude/etc.) and prefer separate branches.

---

## Unattended Inclusion Policy

- Multi-agent unattended runs include unrelated and untracked changes by default.
- Enforce via [`.config/tooling/agents/git.toml`](../../.config/tooling/agents/git.toml) or
  [`.config/tooling/agents/git.unattended.toml`](../../.config/tooling/agents/git.unattended.toml):

  - `auto_include_unrelated=true`
  - `auto_include_untracked=true`
  - `allow_untracked=true` (optional if `auto_include_untracked` is enabled)
  - `max_files`/`max_lines` sized for batch work

- When enabled, agents do not prompt for inclusion; they only log assumptions when scope is
  ambiguous or outside approved boundaries.

---

## Reset

- Delete `var/tools/agents/claims/*` and `var/tools/agents/events.log`, then run `init`.
