# Proposal: Ruff CI Env Test Isolation

## Why

The hosted GitLab Python portability jobs run with `GITLAB_CI=true`. The Ruff wrapper correctly uses
that environment to default `ruff check` to GitLab output, but one unit test asserted the non-CI
command form while inheriting the hosted CI environment.

That makes the proof lane environment-sensitive: the same test passes locally outside CI and fails
in GitLab for Python 3.12 and 3.13.

## What Changes

- Isolate Ruff CLI unit tests from ambient CI output-format environment by default.
- Keep the explicit GitLab auto-output test responsible for enabling `GITLAB_CI=true`.
- Preserve Ruff wrapper runtime behavior.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=ruff-ci-env-test-isolation; reuse=extend; change=Ruff proof-lane
  tests that assert non-CI command shapes must not inherit ambient hosted CI output-format
  variables; facet:surface=cli; facet:lifecycle=validation; facet:authority=repo-local

## Non-Goals

- No change to Ruff command generation semantics.
- No change to hosted CI templates.
- No change to dependency versions or lock files.

## Impact

- Hosted Python portability tests can validate the dependency/tooling upgrade stack under Python
  3.12+ without failing on ambient GitLab environment leakage.
