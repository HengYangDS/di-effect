# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Blocked Task States Require Explicit Reason

Local-first task creation and task status transitions MUST reject `blocked` when no explicit reason
is supplied.

#### Scenario: task add blocked without reason is rejected

- GIVEN an operator runs `task add` with `status=blocked`
- WHEN no reason is supplied
- THEN the control-plane MUST reject task creation
- AND it MUST instruct the operator to provide `--reason`

#### Scenario: task move blocked without reason is rejected

- GIVEN an existing task
- WHEN an operator runs `move` with `status=blocked` and no reason
- THEN the control-plane MUST reject the transition
- AND it MUST NOT append a `task.move` event

### Requirement: Claims Fail Closed On Unsafe Active Coordination

Claim acquisition MUST inspect active local coordination state before writing a lease.

#### Scenario: claim reusing a checkout with another active task is rejected

- GIVEN the current linked checkout root already has a foreign non-stale claim for another task
- WHEN an operator claims a different task from that same checkout
- THEN the control-plane MUST reject the claim
- AND the rejection MUST direct the operator to isolated linked task worktrees

#### Scenario: claim overlapping foreign active files without shared ownership is rejected

- GIVEN the target task overlaps files with a foreign active claimed task
- AND the overlapping files do not resolve through a valid shared-file ownership contract
- WHEN claim acquisition runs
- THEN the control-plane MUST reject the claim before writing the lease

#### Scenario: claim overlapping foreign active files with valid shared ownership is allowed

- GIVEN the target task overlaps files with a foreign active claimed task
- AND all overlapping files are declared in `shared_files`
- AND the overlapping tasks resolve to one `shared_file_owner_task_id`
- WHEN claim acquisition runs
- THEN the control-plane MAY write the claim lease
- AND diagnostics MUST continue to surface the overlap as intentional shared ownership
