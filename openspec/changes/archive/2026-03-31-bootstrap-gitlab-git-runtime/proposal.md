# Proposal: Bootstrap git in GitLab proof lanes

______________________________________________________________________

## Why

Current `dev` runs hosted GitLab proof lanes from `python:3.12-slim`, but the shared GitLab
template still assumes `git` already exists in the container image. That assumption is not stable:
the template itself uses `git cat-file`, `git diff`, and commit-range logic in policy, docs, and
gitleaks paths.

If `git` is absent, hosted proof lanes fail before the actual governed checks run. This is a direct
current-`dev` defect and can be fixed independently from the larger shared convergence branch.

______________________________________________________________________

## What Changes

In scope:

- bootstrap `git` in the GitLab `before_script` when the image does not already provide it
- keep the bootstrap package-manager-aware for common Linux container bases
- add one targeted regression that locks the tracked GitLab template to the git-bootstrap contract

Out of scope:

- replaying the broader runtime, MCP, or YouTrack convergence stack
- changing GitHub Actions behavior
- redesigning broader hosted proof-lane diff scoping or validation policy

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=hosted GitLab proof lanes that execute git-aware proof steps on
  slim Linux images MUST ensure `git` exists before those steps run; facet:surface=gitlab-ci;
  facet:lifecycle=validation; facet:execution=hosted

______________________________________________________________________

## Impact

- Affected code/tests:

  - `.config/ci/gitlab-ci.yml.template`
  - `.gitlab-ci.yml`
  - `tests/unit/scripts/test_check_ci_template_consistency.py`

- Interfaces, migrations, or operational risks:

  - Hosted GitLab proof lanes stop depending on `git` being preinstalled in the base image.
  - The bootstrap remains Linux-container-only and does not add any Windows-only project runtime.
