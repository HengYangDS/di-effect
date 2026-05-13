# Delta for Proof Lane Execution

---

## ADDED Requirements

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
