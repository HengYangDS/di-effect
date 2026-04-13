# Tasks: Bootstrap git in GitLab proof lanes

______________________________________________________________________

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-03-31

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm current `dev` still executes git-aware hosted GitLab proof steps before any explicit git bootstrap.
- [x] 0.2 Keep the fix independent from the shared `task/youtrack-runtime-convergence` branch.
- [x] 0.3 Route the change to `proof-lane-execution` only.

______________________________________________________________________

## Implementation

- [x] 1.1 Bootstrap `git` in the shared GitLab `before_script` when the image does not already provide it.
- [x] 1.2 Sync the generated `.gitlab-ci.yml` from the tracked template.
- [x] 1.3 Add a targeted regression that locks the GitLab template to the git-bootstrap contract.

______________________________________________________________________

## Validation

- [x] 2.1 Run `python -m scripts.sync.sync_ci_templates --target gitlab --check`.
- [x] 2.2 Run `python -m scripts.checks.check_ci_template_consistency`.
- [x] 2.3 Run targeted CI-template unit coverage without the repo-wide coverage gate.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after integration and live-spec synchronization.
