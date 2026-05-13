# Tasks: Harden Hosted CI Cache Artifacts

---

## Status

- State: completed
- Progress: 12/12 completed
- Last Updated: 2026-05-13

---

## Change Preparation

- [x] 0.1 Inspect remote GitLab traces and classify warning ownership.
- [x] 0.2 Reproduce the hosted `.gitlab-ci.yml` local emulator path through the `policy` job.
- [x] 0.3 Identify the cache warning root cause as hidden-only keep files under GitLab cache paths.

---

## Implementation

- [x] 1.1 Replace hidden cache keep files with non-hidden `gitlab-cache.keep` sentinels.
- [x] 1.2 Inject `DI_EFFECT_GITLAB_LOCAL_EMULATOR=1` from the local GitLab emulator command plane.
- [x] 1.3 Gate synthetic Git metadata repair to explicit local emulation or linked worktree
  metadata.
- [x] 1.4 Synchronize hosted and local GitLab template projections.
- [x] 1.5 Update CI docs and the hosted-CI drift skill reference.
- [x] 1.6 Add focused unit coverage for cache sentinels and emulator variables.

---

## Validation

- [x] 2.1 Run template sync, markdown checks, ruff, and focused unit tests.
- [x] 2.2 Run GitLab local `policy` and `ci_fast` emulator jobs with warning scans.
- [x] 2.3 Run GitHub `act` `ci-fast` local validation and classify remaining warnings.
