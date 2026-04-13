# Delta for control-plane-coordination

______________________________________________________________________

## ADDED Requirements

### Requirement: Explicit Task Ref Archive Cleanup Preserves Recovery

The repository MUST provide one explicit local-first task-ref archive cleanup surface that preserves
recoverable history before optional local ref deletion.

#### Scenario: archive cleanup writes recoverable branch bundles

- GIVEN an operator runs `python -m scripts.git.archive_task_branch_refs <task-id>`
- AND each requested branch resolves to one local `task/*` ref that is not checked out in an active
  worktree
- WHEN the archive command completes
- THEN it MUST create one off-repo preservation batch root under `preservation-<repo>` unless an
  explicit archive root override was provided
- AND it MUST write per-branch metadata that includes the local branch head, primary branch head,
  unique-commit log, patch-equivalence report, and a verified `.bundle`
- AND it MUST leave the local refs intact unless `--delete` was explicitly requested

#### Scenario: delete only happens after bundle verification

- GIVEN an operator runs the archive cleanup command with `--delete`
- WHEN bundle creation and `git bundle verify` succeed for every requested branch
- THEN the runtime MUST delete the local refs
- AND it MUST record that deletion in the archive batch README

#### Scenario: active worktree binding blocks task ref deletion

- GIVEN one requested task branch is checked out in an active linked worktree
- WHEN the archive cleanup command runs
- THEN it MUST fail
- AND it MUST identify the bound worktree path
- AND it MUST NOT delete, rebind, or repoint that branch
