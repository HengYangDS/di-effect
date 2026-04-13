# Tasks: Harden patch-equivalent task replay

______________________________________________________________________

## Status

- State: archived
- Progress: 6/6 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the replay failure comes from cherry-pick topology semantics, not from a dirty
  integration worktree or an archive command defect.

______________________________________________________________________

## Implementation

- [x] 1.1 Filter replay commit selection so repeated integration skips commits whose patches are
  already landed in the primary integration branch.
- [x] 1.2 Treat task retirement as landed when the branch has no remaining unlanded patch content
  relative to the primary integration branch.

______________________________________________________________________

## Validation

- [x] 2.1 Add targeted unit coverage for patch-equivalent replay filtering.
- [x] 2.2 Add targeted unit coverage for task retirement after cherry-pick-style landing.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the repeated integration and cleanup flow passes locally.
