## MODIFIED Requirements

### Requirement: Local CI Pipeline Mirrors Hosted CI Validation Surfaces

The local CI pipeline MUST validate hosted CI definitions through a shared hosted-CI stage that can
cover GitHub and GitLab providers without thickening the pipeline entrypoint.

#### Scenario: retired GitLab-specific skip alias is rejected

- GIVEN an operator passes the retired GitLab-specific hosted-CI skip alias
- WHEN `di_effect_tooling.repo.ci.pipeline.control` parses its CLI options
- THEN it MUST reject the unsupported option
- AND operators MUST use `--skip-hosted-ci-lint` to skip the hosted-CI validation stage

## RENAMED Requirements

### Requirement: Local CI Pipeline Mirrors Hosted CI Validation Surfaces

- FROM: compatibility skip flag remains accepted
- TO: retired GitLab-specific skip alias is rejected
- Reason: Hosted-CI validation is provider-neutral; the previous provider-specific skip alias is
  retired and should no longer parse.
