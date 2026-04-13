# Tasks: Archive local task-branch refs

______________________________________________________________________

## Status

- State: archived
- Progress: 11/11 completed
- Last Updated: 2026-03-31

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Route the workflow to `control-plane-coordination` instead of inventing a separate git hygiene capability.
- [x] 0.2 Confirm automatic cleanup should continue to preserve `task/*` refs by default.
- [x] 0.3 Record the local-first preservation boundary before implementation.

______________________________________________________________________

## Implementation

- [x] 1.1 Add one repo helper that archives local task refs into a sibling preservation root.
- [x] 1.2 Add one CLI wrapper that exposes archive-only and archive-plus-delete execution.
- [x] 1.3 Reject task branches that are still bound to an active worktree.
- [x] 1.4 Record branch metadata and verify bundles before optional deletion.
- [x] 1.5 Add regression coverage for real-git archive/delete behavior and CLI summary output.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted unit validation for the helper and CLI wrapper.
- [x] 2.2 Run a CLI help smoke for the new command surface.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the task branch is integrated through `dev`.
