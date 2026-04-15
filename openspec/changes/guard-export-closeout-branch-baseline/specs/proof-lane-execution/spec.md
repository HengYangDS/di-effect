# Spec

---

## ADDED Requirements

### Requirement: Export And Closeout Require An Aligned Promotion Baseline

Local export and closeout flows MUST verify that the tracked promotion baseline remains aligned
across `dev`, `master`, and `integration/dev` before they continue mutating submit refs,
archiving task refs, or removing task worktrees.

#### Scenario: export rejects baseline drift

- GIVEN local branch state where `master` has diverged from `dev`
- WHEN `export_submit_branch` is invoked for a finished task branch
- THEN the command MUST fail before submit-branch materialization continues
- AND the failure MUST instruct operators that the primary promotion path must be aligned first

#### Scenario: closeout rejects baseline drift

- GIVEN local branch state where `integration/dev` or `master` has diverged from `dev`
- WHEN `closeout_task_branch` is invoked for a finished task branch
- THEN the command MUST fail before task archival or worktree removal continues
- AND the failure MUST instruct operators that the primary promotion path must be aligned first

#### Scenario: aligned baseline allows lifecycle actions to continue

- GIVEN local branch state where `dev`, `master`, and `integration/dev` point to the same commit
- WHEN export or closeout runs for a finished task branch
- THEN the baseline guard MUST pass without changing the successful lifecycle behavior
