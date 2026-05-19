# proof-lane-execution Spec Delta

## MODIFIED Requirements

### Requirement: Promotion Readiness Uses Allowed Observation Boundaries

Promotion-readiness checks MUST gather git workspace facts and host-environment readiness through
allowed process or command-plane observation boundaries rather than direct imports from disallowed
module scopes. When strict readiness checks run, the gate graph MUST include generated-artifact,
OpenSpec, whitespace, changed-test, changed-scope Markdown format, and module-dependency contract
preflight checks so common strict-push repair loops are exposed before publication.

#### Scenario: promotion readiness avoids direct git and host-env module edges

- GIVEN `di-effect repo autonomy promotion-readiness` builds its readiness payload
- WHEN it observes branch, dirty state, upstream, or host-env readiness
- THEN it MUST use allowed process or command-plane boundaries for those observations
- AND `repo.autonomy` MUST NOT import disallowed git or host-env runtime modules for that payload
- AND the payload MUST remain read-only and fail-closed when those observations fail

#### Scenario: promotion readiness includes late strict-push repair gates

- GIVEN `di-effect repo autonomy promotion-readiness --run-checks --strict` runs
- AND changed Markdown targets exist in the promotion scope
- WHEN it builds the strict preflight gate graph
- THEN the graph MUST include a changed-scope Markdown format gate
- AND the graph MUST include a module-dependency contract gate
- AND failed rows MUST include remediation commands operators can run before strict push

## ADDED Requirements

### Requirement: Host Env Entry Surface Reuses Prepared Primary Worktree Runtime

Linked task worktrees MUST reuse the primary checkout's import-ready canonical pixi Python before
preparing duplicate task-local host environments. This reuse MUST preserve the current checkout's
`PYTHONPATH`, MUST remain local-only, and MUST fail closed instead of syncing requirements into the
shared primary environment through a task checkout.

#### Scenario: linked task worktree reuses import-ready primary env

- GIVEN the current checkout is a linked task worktree
- AND the primary `dev` worktree has an import-ready canonical pixi Python
- AND the task worktree does not have a local canonical pixi Python
- WHEN the `di-effect` entry surface resolves its interpreter
- THEN it MUST use the primary worktree interpreter
- AND it MUST keep package imports pointed at the task worktree sources
- AND it MUST NOT run pixi or pip to prepare a duplicate task-local host environment

#### Scenario: stale shared env fails closed

- GIVEN the current checkout is a linked task worktree
- AND the primary worktree interpreter exists but is not import-ready for the task checkout
- WHEN the `di-effect` entry surface resolves its interpreter
- THEN it MUST fail with an explicit primary-env remediation
- AND it MUST NOT mutate the shared primary environment from the task checkout
