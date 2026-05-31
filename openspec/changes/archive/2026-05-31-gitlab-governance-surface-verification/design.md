# Design: gitlab-governance-surface-verification

## Owner Boundary

The owner remains the tracked repo governance surface:

- `.config/tooling/repo/repo_root_layout.toml` owns required root project files.
- `.config/tooling/repo/gitlab_branch_governance.toml` owns GitLab branch and project-surface policy
  facts.
- `di-effect repo branch gitlab-governance` owns the local checker.
- GitLab API payloads are evidence inputs, not repository truth.

## Remote Observation Shape

The checker accepts optional JSON payload files captured from GitLab APIs:

- project metadata from `projects/<id>?license=true`
- protected branches from `projects/<id>/protected_branches`
- commit signature from `projects/<id>/repository/commits/<sha>/signature`

When those paths are omitted, the existing local contract check still runs. When supplied, the
checker validates the evidence against tracked policy and reports the exact failing surface.

## `Unverified` Triage

The first classification pass checks these provider surfaces in order:

1. project metadata and root project surface discovery
1. branch protection
1. commit signature verification
1. license detection

The ordering prevents ambiguous UI labels from turning into speculative fixes. A commit signature
failure is distinct from a missing license, a disabled CI/project feature, or a branch protection
mismatch.

## Branch Push Semantics

The current closeout protocol uses maintainer-authorized direct pushes to `dev` and `master` after
local hooks and policy gates pass. The branch governance contract should therefore block ordinary
developer direct push while allowing maintainer closeout or break-glass push where the remote branch
protection model requires that level.

This change keeps `task/*` and `integration/*` local-only and keeps `submit/*` as the remote review
surface. It only makes the public branch protection semantics explicit.
