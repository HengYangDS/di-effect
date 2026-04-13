# Delta for control-plane-coordination

______________________________________________________________________

## ADDED Requirements

### Requirement: Local Branch Promotion Uses a Dedicated Integration Worktree

Local branch integration and release promotion MUST run through one dedicated linked integration
worktree so the primary checkout stays on the canonical integration branch and remains a
coordination-only root.

#### Scenario: task branch integrates into dev through the integration worktree

- GIVEN an operator runs `python -m scripts.git.integrate_task_branch task/demo`
- WHEN the runtime prepares local branch integration
- THEN it MUST create or reuse the canonical linked integration worktree
- AND it MUST apply the source branch there instead of switching the primary checkout away from
  `dev`
- AND it MUST fast-forward the primary checkout on `dev` only after the integration worktree
  succeeds

#### Scenario: local master promotion remains a dev-only fast-forward

- GIVEN local integration updated `dev`
- AND the operator requests `--promote-master`
- WHEN the integration script evaluates the release branch
- THEN it MUST fast-forward `master` only from the integrated `dev` result
- AND it MUST refuse promotion when local `master` is not an ancestor of `dev`

#### Scenario: local-first integration does not require a hosted remote

- GIVEN the repository has no usable hosted remote or the operator omits `--push`
- WHEN local branch integration succeeds
- THEN the workflow MUST still complete the local `task/* -> dev -> master` coordination steps
- AND it MUST NOT require GitLab CI, GitHub Actions, or runner state

#### Scenario: dirty or ambiguous integration state fails closed

- GIVEN the canonical integration worktree already exists
- AND that worktree is dirty or the source branch contains merge commits outside the supported
  replay contract
- WHEN the integration workflow starts
- THEN it MUST fail before mutating `dev` or `master`
- AND it MUST preserve the primary checkout on `dev`

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Primary Checkout Stays Coordination-Only For Tracked Commits

The primary checkout MUST remain the shared coordination root on the integration branch and MUST
NOT be used to create tracked repository commits through ordinary commit, `cherry-pick`, merge
commit, or rebase-created commit entrypoints. Agent-facing tracked workflow instructions MUST
redirect tracked repo changes into linked task worktrees before implementation continues.

#### Scenario: pre-commit rejects tracked staged files in the primary checkout

- GIVEN the current checkout is the primary checkout on `dev`
- AND one or more tracked repo files are staged there
- WHEN the local pre-commit hook runs
- THEN the hook MUST fail before commit creation
- AND the failure MUST direct the operator to create or reuse a linked task worktree

#### Scenario: prepare-commit-msg rejects tracked primary-checkout commit creation

- GIVEN the current checkout is the primary checkout on `dev`
- AND Git has prepared tracked index changes there for `commit`, `cherry-pick`, merge commit, or
  rebase-created commit flow
- WHEN the local `prepare-commit-msg` hook runs
- THEN the hook MUST fail before commit creation
- AND the failure MUST direct the operator to a linked task worktree or the dedicated integration
  worktree

#### Scenario: linked task worktree commit scope remains allowed

- GIVEN the current checkout is a linked task worktree
- AND tracked repo files are staged there
- WHEN the local primary-worktree mutation check runs
- THEN the check MUST pass
- AND existing claim and commit coordination MAY continue

#### Scenario: run_agentic_workflow auto-redirects primary checkout execution into a linked task worktree

- GIVEN an agent starts from the primary checkout
- WHEN `python -m scripts.run.run_agentic_workflow ...` resolves a `control_plane` execution root
- THEN it MUST create or reuse the canonical linked `task/*` worktree before autopilot or commit
  steps run
- AND it MUST execute subsequent automation from that linked worktree root
- AND it MUST preserve the primary checkout on `dev`

#### Scenario: direct autopilot rejects primary checkout execution

- GIVEN the current checkout is the primary checkout on `dev`
- WHEN `python -m di_effect_cli.agents.cli autopilot` runs
- THEN the command MUST fail before claim or commit activity
- AND it MUST direct the operator to a linked task worktree or to
  `python -m scripts.run.run_agentic_workflow` for automatic bootstrap

#### Scenario: tracked agent entry surfaces redirect implementation away from the primary checkout

- GIVEN an agent starts from the primary checkout
- WHEN the task requires tracked repo changes outside the safe automation entry surfaces
- THEN the tracked workflow instructions MUST direct the agent to create or reuse a linked
  `task/*` worktree first
- AND the instructions MUST preserve the primary checkout on `dev`
