# Proposal: Stabilize hosted proof-lane follow-ups

______________________________________________________________________

## Why

The hosted proof lanes on current `dev` still have a few narrow regressions after the MCP smoke
runtime preparation fix landed:

1. the GitLab policy lane can skip generating governed artifact directories and still publish them as
   artifacts;
1. the shared hosted-CI validator can hit `validator=auto` in hosted CI when only unsafe Docker-
   backed GitLab validation remains;
1. the non-scheduled GitLab docs lane still runs repository-wide checks even when only a small docs
   diff changed; and
1. the GitLab policy lane can invoke shared hosted GitHub workflow validation without installing
   `actionlint` first.

These are follow-up proof-lane issues on current `dev`, not a reason to replay the larger
`task/youtrack-runtime-convergence` branch as-is.

______________________________________________________________________

## What Changes

In scope:

- seed hosted GitLab policy artifact directories with placeholders before policy execution
- install `actionlint` in the hosted GitLab policy lane before shared hosted-CI validation can run
- scope the non-scheduled hosted GitLab docs lane to changed Markdown and reStructuredText paths
- skip hosted GitLab auto validation only when no CI-safe backend is available in hosted CI
- add targeted regression coverage for the hosted validator skip and docs path-limited plan

Out of scope:

- replaying the broader runtime, control-plane, or YouTrack convergence stack
- changing explicit GitLab validator selections such as `--validator glab` or `--validator gitlab-ci-local`
- redesigning the hosted proof lanes beyond these narrow current-`dev` follow-ups

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=hosted GitLab proof lanes MUST bootstrap shared hosted validation
  inputs, constrain docs checks to the resolved docs diff outside scheduled audits, and skip only
  unavailable auto-selected GitLab validation backends in hosted CI; facet:surface=gitlab-ci;
  facet:lifecycle=validation; facet:execution=hosted

______________________________________________________________________

## Impact

- Affected code/tests:

  - `.config/ci/gitlab-ci.yml.template`
  - `.gitlab-ci.yml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/gitlab_ci_validation_runtime.py`
  - `scripts/maintenance/gitlab_ci_validation.py`
  - `scripts/maintenance/hosted_ci_validation.py`
  - `scripts/run/doc_checks_plan.py`
  - `tests/unit/di_effect_tooling/test_gitlab_ci_validation_runtime.py`
  - `tests/unit/scripts/test_gitlab_ci_validation.py`
  - `tests/unit/scripts/test_hosted_ci_validation.py`
  - `tests/unit/scripts/test_doc_checks_plan_integrity.py`

- Interfaces, migrations, or operational risks:

  - hosted GitLab auto validation now degrades to an explicit skip only for unavailable auto backend
    selection inside hosted CI; explicit validator requests still fail normally
  - non-scheduled hosted docs lanes stop failing on unrelated full-repository Markdown debt when no
    changed docs are in scope
  - GitLab policy artifact upload paths remain present even when governed generators legitimately
    skip emission
