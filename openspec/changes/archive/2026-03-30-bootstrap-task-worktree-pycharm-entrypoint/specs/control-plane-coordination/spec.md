# Delta for control-plane-coordination

______________________________________________________________________

## ADDED Requirements

### Requirement: Task Worktree Bootstrap Preserves Primary IDE Separation

The repository MUST provide a task-worktree bootstrap workflow that keeps the primary checkout on the canonical integration branch while optionally preparing and opening the created task worktree in its own PyCharm session.

#### Scenario: task bootstrap prepares one isolated PyCharm worktree

- GIVEN an operator runs `python -m scripts.git.create_task_worktree <task-id> --ide-apply --open-pycharm` from the primary checkout
- WHEN the bootstrap command creates the linked task worktree
- THEN it MUST preserve or repair the primary checkout back to the expected integration branch
- AND it MUST apply the tracked PyCharm `.idea` template only inside the created worktree when `--ide-apply` is set
- AND it MUST launch PyCharm against the created worktree path instead of the primary checkout path

#### Scenario: explicit PyCharm request fails closed when no launcher is available

- GIVEN an operator runs the task-worktree bootstrap command with `--open-pycharm`
- AND no explicit launcher, environment override, PATH entry, or supported local install path resolves to a runnable PyCharm launcher
- WHEN launcher resolution completes
- THEN the command MUST fail
- AND the failure MUST direct the operator to pass `--pycharm-launcher` or set `DI_EFFECT_PYCHARM_LAUNCHER` / `PYCHARM_LAUNCHER`
