# Proposal: Publish on GitHub Alone

## Why

The owner decided on 2026-12-16 that this repository goes public on GitHub with its whole history,
and that GitHub is its only remote. Until now it published to one GitLab peer, whose pipeline ran on
this host's guest runners, and DR-0052 had chosen a separate public repository that would start
from one clean commit. Both are replaced.

## What Changes

- `.ethos/release.toml` declares one peer, `github`, in the role `public_distribution`, with the
  workflow `.github/workflows/ci.yml` as its CI surface. The `gitlab` peer is removed.
- The GitLab projection is removed: its entry in `.config/checks/ci-projection/policy.toml`, its
  parameters in `.config/ci/verification.toml`, its runner in `.config/ci/runners.toml`, its source
  contract in `.ethos/profile.toml`, and the generated `.gitlab-ci.yml`.
- The tests that list the pipelines name the workflow alone.
- DR-0054 records the decision and supersedes DR-0052; the decision index and the comments and
  guides that named both forges follow.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

- Publication: `ethos publish` pushes `dev` and `main` to GitHub, whose hosted runners verify them.
  No pipeline runs on this host's guests any more.
- The packages, their code and the accepted requirements do not change.
- The GitLab project, its runners and the local `gitlab` remote are retired outside this Change, by
  the owner's decision for each.
