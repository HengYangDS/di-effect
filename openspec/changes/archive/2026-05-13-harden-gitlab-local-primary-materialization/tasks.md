# Tasks: Harden GitLab Local Primary Materialization

---

## Status

- State: in-progress
- Progress: 8/8 completed
- Last Updated: 2026-05-13

---

## Change Preparation

- [x] 0.1 Reproduce the post-closeout primary-checkout `ci_fast` failure and capture the rsync
  `mkstempsock` exit.
- [x] 0.2 Identify the topology drift between primary `.git/` directories and linked task worktree
  `.git` files.

---

## Implementation

- [x] 1.1 Inject a child-process-scoped `rsync` shim for `di-effect ci gitlab-local`.
- [x] 1.2 Exclude root `.git/` metadata from gitlab-ci-local Docker materialization.
- [x] 1.3 Use canonical text IO helpers for generated shim reads and writes.
- [x] 1.4 Document the fsmonitor/socket materialization drift in CI docs and the hosted-CI drift
  skill reference.

---

## Validation

- [x] 2.1 Add focused unit coverage for the injected rsync shim and `.git/` exclusions.
- [x] 2.2 Run ruff, focused pytest, GitLab local `ci_fast`, closeout, primary-checkout `ci_fast`,
  and remote CI inspection before completion.
