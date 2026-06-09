# Delta for Proof Lane Execution

---

## MODIFIED Requirements

### Requirement: Emulator Bootstrap Warnings Are Owned Or Classified

Local emulator proof lanes MUST make repo-owned bootstrap warnings actionable before remote
publication, and MUST NOT hide command failures while suppressing known legacy-tool noise.

#### Scenario: legacy pip root warning is handled without masking failures

- GIVEN a GitLab local or hosted pre-floor Python lane upgrades or installs packages as root
- AND the active pip does not support `--root-user-action=ignore`
- WHEN the CI bootstrap invokes pip through the repo-owned install wrapper
- THEN the known pip root-user warning line MUST NOT remain as unclassified proof-lane noise
- AND non-root-warning stderr MUST still be emitted
- AND the wrapper MUST return pip's original exit code

#### Scenario: empty cache directories use visible GitLab sentinels

- GIVEN a hosted GitLab job starts with empty pip and uv cache directories
- WHEN the CI bootstrap prepares repo-local cache paths
- THEN the bootstrap MUST seed those cache directories with GitLab-matchable non-hidden sentinel
  entries before GitLab cache upload
- AND the job MUST NOT emit repo-owned `no matching files` warnings for those cache paths

#### Scenario: old Git apply options are detected before handoff fails

- GIVEN a hosted or container Git binary does not support `git apply --allow-empty`
- WHEN task handoff applies a patch payload
- THEN the runtime MUST retry with the older supported option set
- AND the fallback MUST be covered by unit tests rather than patched at the caller

#### Scenario: stale worktree metadata is normalized before closeout audit

- GIVEN `git worktree list` references a worktree path that no longer exists
- WHEN closeout or primary-worktree status resolves task worktrees
- THEN the missing path MUST be classified as prunable or ref-only without running git commands in
  the missing directory

### Requirement: GitLab Local Materialization Excludes Local Git Metadata

`di-effect ci gitlab-local` MUST prevent local-only Git metadata from entering gitlab-ci-local
Docker materialization while preserving the repository working tree, staged/changed scope evidence,
and hosted-CI emulation semantics.

#### Scenario: primary checkout fsmonitor sockets stay out of copied source

- GIVEN the primary checkout has a real `.git/` directory
- AND Git fsmonitor creates a Unix socket under that directory
- WHEN `di-effect ci gitlab-local` invokes gitlab-ci-local for a Docker-backed job
- THEN the materialization rsync MUST exclude the root `.git/` directory
- AND the job MUST NOT fail before execution with `mkstempsock`
- AND the exclusion MUST be scoped to the gitlab-ci-local child process

#### Scenario: linked task worktree behavior remains supported

- GIVEN a linked `task/*` worktree has a `.git` file instead of a root `.git/` directory
- WHEN `di-effect ci gitlab-local` runs from that task worktree
- THEN local changed-scope governance facts MUST still be frontloaded into the job
- AND the task worktree MUST continue to exercise the same CI job surface as hosted emulation

#### Scenario: synthetic Git metadata repair is explicitly emulator-scoped

- GIVEN gitlab-ci-local materializes a linked task worktree without hosted-style Git metadata
- WHEN the GitLab bootstrap evaluates whether to repair synthetic Git metadata
- THEN `di-effect ci gitlab-local` MUST expose an explicit local-emulator marker to the job
- AND the template MAY repair synthetic metadata only when that marker is present or the checkout
  carries linked-worktree metadata
- AND real hosted CI MUST fail closed when Git metadata is missing without the local-emulator marker
