# Delta for control-plane-coordination

______________________________________________________________________

## ADDED Requirements

### Requirement: Task Closeout Audit Fails Closed For Stale Local Branches

The repository MUST classify stale or over-scoped unlanded `task/*` branches as review-required
instead of advertising them as directly closeout-ready.

#### Scenario: audit keeps multi-change task worktree in review

- GIVEN `task/example-fix` is checked out in an active linked worktree
- AND that worktree is clean
- AND that worktree carries more than one active OpenSpec change directory
- WHEN `python -m scripts.git.audit_task_closeout` runs
- THEN the report MUST classify that branch as review-required
- AND it MUST include reason codes showing the branch needs scope review

#### Scenario: audit keeps stale high-divergence branch in review

- GIVEN local `task/example-fix` is unlanded in `dev`
- AND the branch carries an oversized stack of unlanded commits with strong primary drift
- WHEN `python -m scripts.git.audit_task_closeout` runs
- THEN the report MUST classify that branch as review-required
- AND it MUST NOT report that branch as ready to close automatically

______________________________________________________________________

## ADDED Requirements

### Requirement: Task Closeout Command Rejects Review-Required Branches

The explicit local-first task closeout command MUST fail before replay when audit evidence already
shows that the target branch requires manual review.

#### Scenario: closeout rejects stale review-required branch

- GIVEN local `task/example-fix` is unlanded in `dev`
- AND the shared task closeout classification marks that branch as review-required
- WHEN the operator runs `python -m scripts.git.closeout_task_branch task/example-fix`
- THEN the command MUST fail before integration begins
- AND it MUST report the review reason codes and divergence context
