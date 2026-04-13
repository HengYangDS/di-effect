# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Hook Entry Points Reuse Shared Primary Worktree Guard Runners

Git hook entrypoints that enforce primary-worktree invariants MUST launch those guard modules
through one shared hook runner so commit and push stages keep the same invocation contract.

#### Scenario: pre-commit reuses the shared branch and mutation guard runner

- GIVEN the local `pre-commit` hook validates primary-worktree invariants
- WHEN it launches the branch and mutation guard modules
- THEN it MUST route both launches through the shared hook guard helper
- AND non-zero guard exit codes MUST still stop commit creation

#### Scenario: pre-push reuses the shared branch guard runner

- GIVEN the local `pre-push` hook validates the primary checkout branch invariant
- WHEN it launches the branch guard module
- THEN it MUST route that launch through the shared hook guard helper
- AND the push MUST still stop when the branch guard fails
