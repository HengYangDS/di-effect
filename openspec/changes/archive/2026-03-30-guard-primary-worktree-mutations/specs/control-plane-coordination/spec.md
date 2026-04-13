# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Primary Checkout Stays Coordination-Only For Tracked Commits

The primary checkout MUST remain the shared coordination root on the integration branch and MUST
NOT be used to create tracked repository commits. Agent-facing tracked workflow instructions MUST
redirect tracked repo changes into linked task worktrees before implementation continues.

#### Scenario: pre-commit rejects tracked staged files in the primary checkout

- GIVEN the current checkout is the primary checkout on `dev`
- AND one or more tracked repo files are staged there
- WHEN the local pre-commit hook runs
- THEN the hook MUST fail before commit creation
- AND the failure MUST direct the operator to create or reuse a linked task worktree

#### Scenario: linked task worktree commit scope remains allowed

- GIVEN the current checkout is a linked task worktree
- AND tracked repo files are staged there
- WHEN the local primary-worktree mutation check runs
- THEN the check MUST pass
- AND existing claim and commit coordination MAY continue

#### Scenario: tracked agent entry surfaces redirect implementation away from the primary checkout

- GIVEN an agent starts from the primary checkout
- WHEN the task requires tracked repo changes
- THEN the tracked workflow instructions MUST direct the agent to create or reuse a linked
  `task/*` worktree first
- AND the instructions MUST preserve the primary checkout on `dev`
