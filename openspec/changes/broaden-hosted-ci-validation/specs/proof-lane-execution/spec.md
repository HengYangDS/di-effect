# Proof Lane Execution Specification Delta

---

## ADDED Requirements

### Requirement: Local CI Pipeline Mirrors Hosted CI Validation Surfaces

The local CI pipeline MUST validate hosted CI definitions through a shared hosted-CI stage
that can cover GitHub and GitLab providers without thickening the pipeline entrypoint.

#### Scenario: local CI pipeline runs one shared hosted-CI stage

- GIVEN `scripts.run.run_ci_pipeline` builds its stage plan
- WHEN hosted CI validation is enabled
- THEN it MUST include one `hosted_ci_lint` stage
- AND that stage MUST call `scripts.maintenance.hosted_ci_validation`
- AND the downstream `pre_commit`, policy, and test stages MUST keep their existing order

#### Scenario: legacy skip flag remains accepted

- GIVEN an operator still passes `--skip-gitlab-ci-lint`
- WHEN `scripts.run.run_ci_pipeline` parses its CLI options
- THEN it MUST treat that flag as a compatibility alias for `--skip-hosted-ci-lint`
- AND the hosted-CI validation stage MUST be skipped

#### Scenario: shared hosted-CI validator can target one provider or both

- GIVEN `scripts.maintenance.hosted_ci_validation` runs
- WHEN the operator selects `--target github`, `--target gitlab`, or `--target all`
- THEN the validator MUST run only the selected provider validations
- AND GitLab validation MUST continue to reuse the focused GitLab helper layer
