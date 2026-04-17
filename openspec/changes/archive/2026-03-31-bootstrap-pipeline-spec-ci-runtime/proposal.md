# Proposal: Bootstrap pipeline-spec CI runtime

## Why

The hosted `gitleaks` and `precommit` proof lanes still call `python -m pre_commit` without an
explicit `pre-commit` install step. That works only while the dependency remains transitively
available from the broader dev environment, which is brittle for fresh hosted runners and slim CI
images.

The `check_pipeline_specs` entrypoint also imports repo-local reporting helpers at module import
time, before its bootstrap logic can seed the repository Python path. Direct file-path execution in
isolated interpreters therefore fails before the check can establish its own runtime.

---

## What Changes

In scope:

- add explicit `pre-commit` bootstrap steps to hosted GitHub and GitLab `gitleaks` and
  `precommit` proof lanes
- defer `check_pipeline_specs` reporting imports until after repository bootstrap completes
- extend unit coverage for hosted pipeline-spec bootstrap and sync the generated CI files

Out of scope:

- changing the repository pre-commit hook set or gitleaks policy
- changing pipeline-spec validation semantics beyond bootstrap ordering and job prerequisites

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=hosted proof lanes that invoke `python -m pre_commit` MUST
  install `pre-commit` explicitly, and the pipeline-spec validation entrypoint MUST finish repo
  bootstrap before importing repo-local reporting helpers; facet:lifecycle=validation,runtime;
  facet:surface=ci,cli; facet:consumer=agent,hybrid; facet:authority=repo-local

---

## Impact

- [`.config/ci/github-actions.yml.template`](../../../../.config/ci/github-actions.yml.template)
- [`.config/ci/gitlab-ci.yml.template`](../../../../.config/ci/gitlab-ci.yml.template)
- [`.github/workflows/ci.yml`](../../../../.github/workflows/ci.yml)
- [`.gitlab-ci.yml`](../../../../.gitlab-ci.yml)
- [`scripts/checks/check_pipeline_specs.py`](../../../../scripts/checks/check_pipeline_specs.py)
- [`tests/unit/scripts/test_check_pipeline_specs.py`](../../../../tests/unit/scripts/test_check_pipeline_specs.py)
