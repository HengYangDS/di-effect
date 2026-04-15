# Spec

---

## MODIFIED Requirements

### Requirement: Hook Entry Points Reuse Shared Primary Worktree Guard Runners

Git hook entrypoints that enforce primary-worktree invariants MUST launch those guard modules
through one shared hook runner so commit and push stages keep the same invocation contract.

#### Scenario: pre-commit reuses the shared branch and mutation guard runner

- GIVEN the local `pre-commit` hook validates primary-worktree invariants
- WHEN it launches the branch and mutation guard modules
- THEN it MUST route both launches through the shared hook guard helper
- AND non-zero guard exit codes MUST still stop commit creation

#### Scenario: pre-push reuses the shared branch and mutation guard runner

- GIVEN the local `pre-push` hook validates primary-worktree invariants before dispatching proof steps
- WHEN it launches the branch guard module and the branch guard succeeds
- THEN it MUST route the subsequent mutation guard launch through the shared hook guard helper
- AND non-zero mutation-guard exit codes MUST still stop the push before semantic checks start

#### Scenario: pre-push short-circuits when the branch guard fails

- GIVEN the local `pre-push` hook validates primary-worktree invariants
- WHEN the shared branch guard returns a non-zero status
- THEN the hook MUST stop immediately
- AND it MUST NOT launch the shared mutation guard runner for that push attempt
