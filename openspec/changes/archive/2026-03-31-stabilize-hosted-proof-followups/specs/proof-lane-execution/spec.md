# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Hosted GitLab Proof Lanes Stay Within Runner-Safe Validation Scope

Hosted GitLab proof lanes MUST bootstrap the validation inputs they depend on, constrain change-
scoped documentation proof to changed docs, and avoid auto-selecting GitLab validator backends that
are not CI-safe in the hosted runner environment.

#### Scenario: hosted GitLab policy lane prepares shared validation inputs and artifact paths

- GIVEN the hosted GitLab policy lane runs the shared policy entrypoint on a Linux runner
- WHEN the lane prepares its proof inputs before policy execution
- THEN it MUST seed the declared policy artifact directories so artifact publication remains stable
  even when optional generators skip output
- AND it MUST install `actionlint` before shared hosted-CI validation can lint GitHub workflows

#### Scenario: hosted documentation proof lanes stay within the CI diff scope

- GIVEN a hosted GitLab documentation proof lane runs outside scheduled full-audit pipelines
- WHEN the lane resolves the provider base/head refs for the current branch or merge request
- THEN it MUST pass only the changed Markdown and reStructuredText paths into the repository doc
  checks
- AND it MUST keep scheduled documentation audits on the full repository scope
- AND it MUST NOT fail only because of unrelated documentation baseline debt outside the resolved
  diff scope

#### Scenario: hosted GitLab validation only auto-selects CI-safe validator backends

- GIVEN a hosted proof-lane validation step runs GitLab CI definition checks with `validator=auto`
- AND API-backed `glab` validation is unavailable or unusable in that environment
- AND the remaining fallback is the Docker-backed `gitlab-ci-local` emulator
- WHEN the hosted runner cannot execute Docker-backed GitLab validation safely
- THEN auto-selection MUST NOT choose `gitlab-ci-local`
- AND the hosted validation entrypoint MUST emit an explicit skip instead of failing only because
  no CI-safe GitLab validator backend is available
