# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Proof Lanes Emit Liveness Signals During Silent Long-Running Work

The repository MUST keep interactive proof lanes observable during silent long-running commands by
streaming subprocess output when available and emitting periodic liveness messages when output is
temporarily absent.

#### Scenario: pre-commit command stays silent long enough to require a heartbeat

- GIVEN `.githooks/pre-commit` launches a long-running subprocess
- AND the subprocess emits no output for longer than the configured heartbeat interval
- WHEN the hook waits for completion
- THEN the hook MUST emit a liveness message that names the still-running command
- AND any configured timeout MUST remain opt-in rather than enabled by default

#### Scenario: shared evidence session runs without an evidence log directory

- GIVEN `EvidenceSession.run_command()` executes a long-running subprocess
- AND no evidence log handle is configured
- WHEN the subprocess stays silent between output events
- THEN the command output MUST still stream to stdout
- AND the session MUST still emit heartbeat or timeout messages through the shared runtime surface

### Requirement: New-Branch Pre-Push Preserves Diff-Aware Scope

The repository pre-push hook MUST preserve diff-aware scope for new-branch pushes when it can
derive a merge-base from the tracked remote default head.

#### Scenario: new branch push resolves scope from remote default head

- GIVEN a push updates a local branch whose remote SHA is the zero object
- AND `refs/remotes/origin/HEAD` resolves to a tracked remote default branch
- WHEN `.githooks/pre-push` computes changed files
- THEN it MUST derive a fork-point or merge-base from that default branch to the local commit
- AND the hook MUST diff from that base to the local commit before deciding whether template checks
  are required

### Requirement: Full Policy Mode Reuses Safe Read-Only Acceleration

The repository MUST limit bounded read-only parallelism and cache-backed env overrides in
`python -m scripts.run.run_policy --mode full` to accelerators that preserve repo-wide proof
scope.

#### Scenario: full mode batches read-only steps in parallel

- GIVEN `python -m scripts.run.run_policy --mode full`
- AND a policy group contains read-only steps that do not mutate shared state
- WHEN the runtime builds the execution batch
- THEN it MAY execute those steps in bounded parallel workers
- AND the retained timing evidence MUST still represent the same full-scan proof surface

#### Scenario: full mode reuses cache-backed overrides without changing coverage

- GIVEN a read-only full-mode step has a cache-backed environment override that is already accepted
  for faster lanes
- WHEN that override is marked safe for full-mode reuse
- THEN `run_policy --mode full` MAY apply the same override
- AND the step MUST still verify the full repository scope rather than a changed-only subset

### Requirement: Policy Runtime Propagates Resolved Changed Scope to Nested Checks

The repository MUST propagate the exact changed-only scope resolved by `run_policy` to nested
checks that consume the shared changed-files manifest contract, and MUST clear inherited manifest
scope when the active policy run requires repo-wide validation.

#### Scenario: changed-only policy run materializes its resolved scope for nested checks

- GIVEN `python -m scripts.run.run_policy --mode fast --changed-only` resolves a concrete changed
  file list
- WHEN the runtime launches nested checks that call `git_changed_files(root, base=None, head=None)`
- THEN the runtime MUST write the resolved changed-file list to a manifest
- AND it MUST point `DI_EFFECT_CHANGED_FILES_MANIFEST` at that manifest for downstream steps
- AND nested checks MUST evaluate the same changed scope as the parent policy run

#### Scenario: full policy run clears inherited manifest scope

- GIVEN a parent shell already exports `DI_EFFECT_CHANGED_FILES_MANIFEST`
- AND `python -m scripts.run.run_policy --mode full` requires repo-wide validation
- WHEN the runtime launches nested checks
- THEN it MUST clear the inherited manifest env for those downstream steps
- AND nested checks MUST retain repo-wide validation semantics rather than reusing stale
  changed-only scope
