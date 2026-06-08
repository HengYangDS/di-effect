## MODIFIED Requirements

### Requirement: Closure Validation Drift Closes Through Task Worktrees

Closure validation that discovers or produces tracked repository artifact drift MUST close that
drift through a linked `task/*` worktree, OpenSpec cycle when the batch phase is OpenSpec-governed,
local commit, and `di-effect repo task-branch closeout`, while the primary checkout remains the
coordination root on `dev`.

#### Scenario: tracked closure validation drift opens a narrow task worktree

- FROM Scenario: tracked final validation drift opens a narrow task worktree
- TO Scenario: tracked closure validation drift opens a narrow task worktree
- GIVEN a closure validation sweep from the primary checkout reports tracked drift in DocOS
  artifacts, OpenSpec archive state, generated package metadata, decision artifacts, or another
  tracked generated surface
- WHEN fixing the drift requires modifying tracked files
- THEN maintainers or agents MUST restore the primary checkout to a clean coordination state
- AND they MUST perform the tracked fix in a linked `task/*` worktree with a narrow subject
- AND they MUST close the task through local closeout rather than committing directly on `dev`

#### Scenario: read-only closure validation does not require a new task

- FROM Scenario: read-only final validation does not require a new task
- TO Scenario: read-only closure validation does not require a new task
- GIVEN closure validation commands only read tracked files, inspect worktrees, or write ignored
  local reports under `var/`
- WHEN those commands do not modify tracked files
- THEN the validation MAY remain a read-only primary-checkout coordination activity
- AND no new task branch is required solely for the read-only audit

#### Scenario: unrelated worktrees remain out of scope

- GIVEN closure validation lists local task worktrees that were not created for the current batch
- WHEN the batch closes its own worktrees
- THEN unrelated worktrees MUST be reported as existing local state only
- AND the closure validation task MUST NOT delete, rebase, restore, or otherwise mutate those
  unrelated worktrees unless a separate governed task owns that cleanup

## RENAMED Requirements

### Requirement: Closure Validation Drift Closes Through Task Worktrees

- FROM: Final Validation Drift Closes Through Task Worktrees
- TO: Closure Validation Drift Closes Through Task Worktrees
- Reason: The governed state is closure validation of tracked artifact drift, not an unstable
  relative validation phase label.
