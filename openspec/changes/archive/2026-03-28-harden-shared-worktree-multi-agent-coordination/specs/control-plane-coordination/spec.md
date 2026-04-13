# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Shared Files Require One Shared-File Owner Task

The control-plane MUST treat overlapping task files as blocked by default.
An overlapping file becomes intentionally shareable only when every participating task declares the
file in `shared_files` and every declaration resolves to one `shared_file_owner_task_id`.
Only the shared-file owner task may commit that shared file.

#### Scenario: owner task may commit an intentionally shared file

- GIVEN task `task-a` and task `task-b` both include `pyproject.toml` in `task.files`
- AND both tasks declare `pyproject.toml` in `shared_files`
- AND both tasks declare `shared_file_owner_task_id=task-a`
- WHEN `task-a` plans a commit that includes `pyproject.toml`
- THEN the commit plan MUST allow the shared file
- AND the shared file MUST remain visible as owned shared overlap in diagnostics

#### Scenario: non-owner task is rejected for a shared file

- GIVEN task `task-a` and task `task-b` both include `pyproject.toml` in `task.files`
- AND both tasks declare `pyproject.toml` in `shared_files`
- AND both tasks declare `shared_file_owner_task_id=task-a`
- WHEN `task-b` plans a commit that includes `pyproject.toml`
- THEN the control-plane MUST reject the commit plan
- AND the rejection MUST state that only the shared-file owner task may commit the shared file

#### Scenario: shared declaration without one owner is invalid

- GIVEN overlapping tasks declare the same file as shared
- AND the overlapping tasks do not resolve to exactly one shared-file owner task id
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
