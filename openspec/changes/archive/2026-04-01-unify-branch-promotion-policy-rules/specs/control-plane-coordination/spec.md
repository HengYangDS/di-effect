# Spec

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Local Branch Promotion Uses a Dedicated Integration Worktree

Local branch integration and release promotion MUST run through one dedicated linked integration
worktree so the primary checkout stays on the canonical integration branch and remains a
coordination-only root. Internal replay and fast-forward git plumbing for that promotion path MUST
isolate repository hook execution so local hook side effects cannot mutate the worktree during
integration itself. Local branch-publication guards and reviewed promotion checks for the tracked
`submit/* -> dev -> master` lifecycle MUST derive branch-role decisions from the same canonical
evaluator so local-first and hosted collaboration cannot drift.

#### Scenario: remote review publication requires a local review branch

- GIVEN the tracked collaboration workflow treats `submit/*` as the only remote review-candidate
  branch role
- WHEN a push attempts to publish a remote `submit/*` ref from a non-`submit/*` local branch
- THEN the pre-push guard MUST reject that publication
- AND remediation MUST direct the operator to materialize and push a local `submit/*` branch first

#### Scenario: review publication resolves HEAD to the active local branch

- GIVEN a push payload uses `HEAD` as the local ref name
- WHEN the pre-push branch-publication policy evaluates whether the push may publish a remote
  `submit/*` ref
- THEN the guard MUST resolve `HEAD` back to the active local branch name before applying branch
  role checks
- AND a local `task/*` or `integration/*` branch MUST still be rejected even when the push refspec
  uses `HEAD`

#### Scenario: local and hosted branch-role enforcement stay single-sourced

- GIVEN the repository enforces branch roles in both local push guards and hosted promotion checks
- WHEN either surface classifies review, integration, release, or local-only branches
- THEN both surfaces MUST derive those decisions from the same canonical evaluator
- AND the tracked lifecycle MUST remain `task/* -> integration/* -> submit/* -> dev -> master`
