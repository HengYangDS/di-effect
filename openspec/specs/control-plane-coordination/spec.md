# Control Plane Coordination Specification

---

## Purpose

Multi-agent coordination state, claim isolation, and master-provider rules.

---

## Requirements

### Requirement: Single-Master Provider

The work-tracking control plane MUST enforce exactly one master provider at any time.

#### Scenario: Master provider mismatch

- GIVEN the control plane lock specifies `youtrack` as master
- WHEN a runtime check detects `gitlab` is configured as default
- THEN the check MUST fail with a provider mismatch error

#### Scenario: Consistent master

- GIVEN both default and master provider are `youtrack`
- WHEN the control plane lock check runs
- THEN the check passes with no issues

### Requirement: Multi-Agent Shared State Isolation

Multi-agent coordination MUST maintain claim isolation when multiple agents operate concurrently on the shared control-plane state.

#### Scenario: Dual-agent parallel claim and release

- GIVEN two agents with distinct AGENT_ID values
- WHEN both agents claim different tasks concurrently
- THEN the board MUST render each agent's claim independently
- AND releasing one agent's claim MUST NOT affect the other agent's claim

### Requirement: Task Contracts Use One `responsible_agent_id`

The control-plane MUST encode task-contract accountability with `responsible_agent_id`.
This field is distinct from transient claim holders and from `shared_file_owner_task_id`.
The live task-contract field MUST NOT use the ambiguous bare key `owner`.

#### Scenario: task contract keeps accountable agent separate from claim state

- GIVEN task intake records contract fields for one task
- WHEN the control-plane persists or projects task accountability
- THEN it MUST store the accountable agent under `responsible_agent_id`
- AND active claim state MUST remain separate from that task-contract field
- AND `shared_file_owner_task_id` MUST remain separate from both concepts

### Requirement: Shared Files Require One `shared_file_owner_task_id`

The control-plane MUST treat overlapping task files as blocked by default.
An overlapping file becomes intentionally shareable only when every participating task declares the
file in `shared_files` and every declaration resolves to one `shared_file_owner_task_id`.
Only the task named by `shared_file_owner_task_id` may commit that shared file.

#### Scenario: task named by `shared_file_owner_task_id` may commit an intentionally shared file

- GIVEN task `task-a` and task `task-b` both include [`pyproject.toml`](../../../pyproject.toml)
  in `task.files`

- AND both tasks declare [`pyproject.toml`](../../../pyproject.toml) in `shared_files`
- AND both tasks declare `shared_file_owner_task_id=task-a`
- WHEN `task-a` plans a commit that includes [`pyproject.toml`](../../../pyproject.toml)
- THEN the commit plan MUST allow the shared file
- AND the shared file MUST remain visible as owned shared overlap in diagnostics

#### Scenario: task outside `shared_file_owner_task_id` is rejected for a shared file

- GIVEN task `task-a` and task `task-b` both include [`pyproject.toml`](../../../pyproject.toml)
  in `task.files`

- AND both tasks declare [`pyproject.toml`](../../../pyproject.toml) in `shared_files`
- AND both tasks declare `shared_file_owner_task_id=task-a`
- WHEN `task-b` plans a commit that includes [`pyproject.toml`](../../../pyproject.toml)
- THEN the control-plane MUST reject the commit plan
- AND the rejection MUST state that only the task named by `shared_file_owner_task_id` may commit the shared file

#### Scenario: shared declaration without one `shared_file_owner_task_id` is invalid

- GIVEN overlapping tasks declare the same file as shared
- AND the overlapping tasks do not resolve to exactly one task id through `shared_file_owner_task_id`
- WHEN diagnostics or commit planning analyze the overlap
- THEN the overlap MUST be reported as invalid shared ownership
- AND commits touching that file MUST be rejected until ownership is fixed

### Requirement: Shared-Worktree Branch Switching Preserves Foreign Claims

When multiple agents share one repository worktree, the control-plane MUST NOT automatically switch
branches if doing so would disrupt foreign active claims.

#### Scenario: foreign active claim blocks automatic checkout

- GIVEN the current worktree branch is not the target task branch
- AND a foreign agent holds another active non-stale claim in the same control-plane
- WHEN commit planning or execution attempts automatic branch checkout
- THEN the control-plane MUST reject the branch switch
- AND the rejection MUST direct the operator to `branch_strategy=none` or isolated worktrees

### Requirement: Push Coordination Defers Rather Than Herds

Push automation MUST support pacing so many agents do not immediately stack expensive push
operations on one shared repository.

#### Scenario: recent foreign push defers a new push attempt

- GIVEN task `task-a` is ready to commit with `push=true`
- AND a different task from another agent pushed recently within the configured cooldown window
- WHEN `task-a` executes the commit workflow
- THEN the commit MUST still succeed
- AND the push attempt MUST be deferred rather than failed
- AND the workflow MUST surface the cooldown reason in machine-readable output or the human plan

### Requirement: Task Commit Cadence Is Observable From Event History

Task rhythm MUST be observable without inventing a second task-state ledger.

#### Scenario: cadence drift is reported from commit notes

- GIVEN a claimed task declares `commit_cadence_minutes`
- AND the task has no recent commit note within that cadence window
- WHEN diagnostics analyze the control-plane state
- THEN diagnostics MUST warn that the task missed commit cadence
- AND diagnostics MUST suggest restoring commit rhythm for that task

### Requirement: Shared-Worktree Collaboration Profiles Preserve Guardrail Wiring

Tracked collaboration git profiles that participate in shared-worktree commit flow MUST keep the
universal-gate pre-commit entrypoint and shared-worktree safety guardrails in the tracked files.

#### Scenario: interactive and unattended profiles prepend explicit universal gate execution

- GIVEN the tracked interactive and unattended collaboration git profiles
- WHEN the repository validates their contract
- THEN [`.config/tooling/agents/profiles/interactive.toml`](../../../.config/tooling/agents/profiles/interactive.toml)
  MUST prepend
  `python -m scripts.run.run_universal_gate --stage commit --execute --source agent_profile_interactive`
  in `pre_commit_commands`

- AND [`.config/tooling/agents/profiles/unattended.toml`](../../../.config/tooling/agents/profiles/unattended.toml)
  MUST prepend
  `python -m scripts.run.run_universal_gate --stage commit --execute --source agent_profile_unattended`
  in `pre_commit_commands`

#### Scenario: unattended profile stays aligned with unattended git policy semantics

- GIVEN [`.config/tooling/agents/git.unattended.toml`](../../../.config/tooling/agents/git.unattended.toml)
- AND [`.config/tooling/agents/profiles/unattended.toml`](../../../.config/tooling/agents/profiles/unattended.toml)
- WHEN the repository validates their shared-worktree safety contract
- THEN the tracked unattended profile MUST preserve the same values for
  `branch_strategy`, `auto_include_unrelated`, `auto_include_untracked`, `auto_commit`, `auto_push`,
  `protect_shared_worktree_branch_switch`, and `push_cooldown_seconds`

- AND [`.config/tooling/agents/git.toml`](../../../.config/tooling/agents/git.toml),
  [`.config/tooling/agents/git.unattended.toml`](../../../.config/tooling/agents/git.unattended.toml),
  [`.config/tooling/agents/profiles/interactive.toml`](../../../.config/tooling/agents/profiles/interactive.toml),
  and [`.config/tooling/agents/profiles/unattended.toml`](../../../.config/tooling/agents/profiles/unattended.toml)
  MUST keep `protect_shared_worktree_branch_switch = true`

### Requirement: Isolated Worktree Control-Plane Commands Bind to the Current Checkout Root

Control-plane commands MUST resolve their repository root from the current checkout when they
run inside a recognizable repo checkout, even if the Python package was loaded from a different
installed checkout. Default control-plane state paths under `var/tools/agents/` MUST follow the
same resolved checkout root.

#### Scenario: isolated worktree command prefers the current checkout root

- GIVEN an operator runs `python -m di_effect_cli.agents.cli ...` from a nested directory inside
  an isolated `git worktree`

- AND the loaded `di_effect_cli` package may live under a different canonical checkout
- WHEN the control-plane resolves its repo root and default state paths
- THEN it MUST use the current checkout root discovered from the command's working directory
- AND the default control-plane state paths MUST live under that checkout's `var/tools/agents/`

#### Scenario: non-checkout invocation falls back to the canonical installed root

- GIVEN the current working directory is not inside a recognizable repository checkout
- WHEN the control-plane resolves its repo root
- THEN it MAY fall back to the canonical installed-package checkout root
- AND that fallback MUST preserve existing non-checkout behavior
