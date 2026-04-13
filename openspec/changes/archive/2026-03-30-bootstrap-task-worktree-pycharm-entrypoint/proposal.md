# Proposal: Bootstrap task worktree PyCharm entrypoint

______________________________________________________________________

## Why

The repository already depends on one primary checkout that stays on the integration branch and one or more linked task worktrees for isolated implementation. That invariant is frequently violated in daily IDE use because PyCharm makes branch switching cheap inside one window, while the safe workflow requires the primary checkout to remain on `dev` and task work to happen in separate worktree windows.

The fix needs to be executable rather than advisory. The task-worktree bootstrap command should create the linked worktree, preserve or repair the primary checkout invariant, and optionally prepare and open the new worktree in PyCharm so operators do not repurpose the primary checkout window.

______________________________________________________________________

## What Changes

In scope:

- add task-worktree bootstrap options that can apply the tracked PyCharm `.idea` template inside the created worktree
- add launcher resolution and fail-closed error handling for optional PyCharm startup from the bootstrap command
- document the canonical multi-worktree PyCharm workflow with the primary checkout pinned to `dev`

Out of scope:

- changing the canonical promotion path `task/* -> dev -> master`
- introducing editor-specific state into the shared control-plane runtime under `var/tools/agents/`
- enforcing IDE window ownership through remote CI or hosted runners

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=task worktree bootstrap MUST preserve the primary checkout integration-branch invariant while optionally preparing and opening the created worktree in its own PyCharm session; facet:lifecycle=implementation,runtime; facet:surface=cli,docs; facet:consumer=human,agent; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [`scripts/git/create_task_worktree.py`](../../../../scripts/git/create_task_worktree.py)
  - [`tests/unit/scripts/test_create_task_worktree.py`](../../../../tests/unit/scripts/test_create_task_worktree.py)
  - [`docs/guides/reference/ide-tooling.md`](../../../../docs/guides/reference/ide-tooling.md)
  - [`openspec/changes/archive/2026-03-30-bootstrap-task-worktree-pycharm-entrypoint/`](./)

- Interfaces, migrations, or operational risks:

  - local PyCharm launch remains workstation-dependent, so launcher discovery MUST fail closed with an explicit override path instead of silently reusing the wrong checkout
