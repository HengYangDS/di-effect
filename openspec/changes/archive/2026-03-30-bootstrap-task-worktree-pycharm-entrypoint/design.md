# Design: Bootstrap task worktree PyCharm entrypoint

______________________________________________________________________

## Context

The repository has one primary checkout that owns shared runtime state and should remain on `dev`. Task implementation belongs in linked `task/*` worktrees. The existing guard can repair the primary checkout branch, but the operator still has too much manual IDE work: create the worktree, apply tracked `.idea` settings, and open the task worktree in a separate PyCharm window. That manual gap is where branch drift and wrong-window edits happen.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- make the safe multi-worktree PyCharm flow a first-class command path
- keep the primary checkout on the integration branch while task work is bootstrapped elsewhere
- keep launcher discovery and failure handling explicit so workstation variance does not hide errors

**Non-Goals:**

- manage PyCharm project state through shared repo runtime files
- support arbitrary editors in this change
- replace the existing primary checkout repair logic or task-branch naming rules

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change <slug>` lifecycle scaffolding
  - the live `control-plane-coordination` capability as the single owner of primary-checkout and worktree isolation rules

- Repo-local extensions retained:

  - `scripts.git.create_task_worktree` remains the operational bootstrap surface for linked worktrees
  - `python -m scripts.run.run_ide_apply --ide-dir .idea` remains the tracked local IDE template application entrypoint

- Rejected parallel workflow:

  - manual branch switching inside the primary PyCharm project was rejected because it relies on operator discipline instead of preserving the invariant in the workflow itself

______________________________________________________________________

## Decisions

- The primary checkout stays the canonical integration root. Task bootstrap may repair that checkout, but task implementation still happens only in the created linked worktree.
- IDE post-actions stay optional and local. `--ide-apply` and `--open-pycharm` are explicit flags so headless and non-PyCharm users keep the old behavior.
- PyCharm startup targets the created worktree path, never the primary checkout path. That makes the safe window separation the default outcome when operators ask for IDE help.
- Launcher resolution uses one deterministic order: explicit option, environment override, executable lookup, then common Windows install paths. Failure stays explicit rather than silently skipping the request.
- Capability routing stays in `control-plane-coordination` because the stable invariant is multi-agent checkout isolation around one canonical integration root, not generic IDE tooling.

______________________________________________________________________

## Risks / Trade-offs

- Risk: local launcher discovery may vary by workstation. Mitigation: expose `--pycharm-launcher` plus environment overrides and fail with a direct remediation message.
- Risk: optional IDE launch happens after worktree creation, so a launcher failure can leave a valid worktree behind. Mitigation: keep the failure explicit and non-destructive so the operator can open that worktree manually.
- Trade-off: PyCharm-specific support is intentionally narrow. That keeps the change aligned with the concrete failure mode instead of inventing an editor abstraction that the repo does not need yet.

______________________________________________________________________

## Migration Plan

- create new task worktrees from the primary checkout with `python -m scripts.git.create_task_worktree <task-id> --ide-apply --open-pycharm`
- keep the main `di-effect` PyCharm window on `dev` and treat it as the shared integration view only
- open each task worktree in its own PyCharm window and do branch-local edits there

______________________________________________________________________

## Open Questions

- None. PyCharm launcher variability is intentionally handled through explicit overrides rather than more workflow branches.
