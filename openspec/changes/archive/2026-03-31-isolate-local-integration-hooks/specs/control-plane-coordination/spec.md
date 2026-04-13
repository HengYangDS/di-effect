# Spec

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Local Branch Promotion Uses a Dedicated Integration Worktree

Local branch integration and release promotion MUST run through one dedicated linked integration
worktree so the primary checkout stays on the canonical integration branch and remains a
coordination-only root. Internal replay and fast-forward git plumbing for that promotion path MUST
isolate repository hook execution so local hook side effects cannot mutate the worktree during
integration itself.

#### Scenario: task branch integrates into dev through the integration worktree

- GIVEN an operator runs `python -m scripts.git.integrate_task_branch task/demo`
- WHEN the runtime prepares local branch integration
- THEN it MUST create or reuse the canonical linked integration worktree
- AND it MUST apply the source branch there instead of switching the primary checkout away from
  `dev`
- AND it MUST disable repository hook execution for the internal replay and fast-forward plumbing
- AND it MUST fast-forward the primary checkout on `dev` only after the hook-isolated integration
  worktree succeeds
