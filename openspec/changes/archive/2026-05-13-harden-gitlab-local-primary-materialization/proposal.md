# Proposal: Harden GitLab Local Primary Materialization

---

## Why

`di-effect ci gitlab-local` can pass from a linked task worktree and still fail from the primary
checkout before the CI job starts. The primary checkout owns a real `.git/` directory, and Git
fsmonitor can create Unix sockets under that directory. gitlab-ci-local's Docker materialization
uses `rsync` over the working tree; without a repo-owned guard, that rsync can try to copy the
socket and fail with `mkstempsock`.

This is a local emulator drift problem, not a product test failure. The command plane must normalize
primary and linked-worktree materialization before remote verification.

---

## What Changes

In scope:

- Inject a repo-local `rsync` shim for `di-effect ci gitlab-local` subprocesses.
- Exclude the root `.git/` directory from gitlab-ci-local Docker materialization.
- Keep the shim scoped to the child process PATH and generated under `var/tmp/ci/gitlab-local/bin`.
- Add unit coverage for the injected shim and the `.git/` exclusion contract.
- Record the primary-checkout fsmonitor/socket drift pattern in CI docs and the hosted-CI drift
  skill reference.

Out of scope:

- Replacing gitlab-ci-local or changing hosted GitLab behavior.
- Deleting unrelated historical task worktrees.
- Publishing `task/*` or `integration/*` branches.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=gitlab-local-materialization; reuse=extend; change=local GitLab CI
  emulation must exclude local-only Git metadata such as primary checkout `.git/` directories and
  fsmonitor sockets from Docker materialization while preserving repo-owned changed-scope proof;
  facet:lifecycle=validation,runtime; facet:surface=cli; facet:execution=container;
  facet:consumer=agent,human; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/ci/emulation/gitlab_local.py`
  - `tests/unit/di_effect_tooling/repo/ci/emulation/test_gitlab_local.py`
  - `.config/ci/README.md`
  - `skills/di-effect-ci-emulator-drift-triage/references/hosted_ci_drift_reference.md`
  - `openspec/specs/proof-lane-execution/spec.md`

- Operational risks:

  - The shim must remain child-process scoped so normal user `rsync` behavior is unchanged.
  - GitLab local proof must be rerun after closeout from the primary checkout, because that is the
    topology that exposed the socket copy failure.
