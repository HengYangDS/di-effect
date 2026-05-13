# Proposal: Harden Hosted CI Cache Artifacts

---

## Why

Remote GitLab policy jobs can pass their functional gates while still emitting repo-owned cache
upload warnings. The observed warnings came from `var/cache/pip` and `var/cache/uv`: the bootstrap
created hidden-only keep files, but GitLab cache matching treated those paths as empty and reported
`no matching files`.

The same hardening pass also exposed a local-emulator drift boundary. `gitlab-ci-local` materializes
linked task worktrees without normal Git metadata, so the hosted template needs an explicit
local-emulator marker before it repairs synthetic Git state. Real hosted CI must still fail closed
when Git metadata is unexpectedly unavailable.

---

## What Changes

In scope:

- Seed GitLab cache directories with non-hidden `gitlab-cache.keep` sentinel entries.
- Keep hosted `.gitlab-ci.yml` synchronized with the template projection.
- Mark local GitLab emulator jobs with `DI_EFFECT_GITLAB_LOCAL_EMULATOR=1`.
- Restrict synthetic Git metadata repair to explicit local emulation or linked-worktree metadata.
- Add focused unit coverage for the emulator marker and cache bootstrap paths.
- Document the warning triage rule in CI docs and the hosted-CI drift skill reference.

Out of scope:

- Changing GitHub Actions cache behavior.
- Suppressing third-party package manager warnings that are not repo-owned.
- Publishing `task/*` or `integration/*` branches.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-ci-cache-artifacts; reuse=extend; change=hosted and local
  GitLab proof lanes must seed cache paths with GitLab-matchable non-hidden sentinels and must gate
  synthetic local-emulator Git metadata repair behind an explicit marker;
  facet:lifecycle=validation, runtime; facet:surface=cli,docs; facet:execution=container,host;
  facet:consumer=agent, human; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `.config/ci/gitlab-ci.yml.template`
  - `.gitlab-ci.yml`
  - `.config/ci/gitlab-ci.local.yml`
  - `.config/ci/gitlab-ci.local.matrix.yml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/ci/emulation/gitlab_local.py`
  - `tests/unit/di_effect_tooling/repo/ci/emulation/test_gitlab_local.py`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py`
  - `.config/ci/README.md`
  - `skills/di-effect-ci-emulator-drift-triage/references/hosted_ci_drift_reference.md`

- Operational risks:

  - Local emulator repairs must not accidentally weaken hosted Git metadata checks.
  - Cache warning scans must continue distinguishing repo-owned `no matching files` warnings from
    third-party package-manager noise.
